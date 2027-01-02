"""Typed general web-search adapter contracts and truthful provider capability reporting.

Supports:
- Tavily Search API (`tavily` key in owner vault) -> general web search
- Brave Search API (`brave` key in owner vault) -> general web search
- Wikipedia MediaWiki API (no key required) -> explicitly labeled `encyclopedia_only`

Guarantees:
- Never masquerades Wikipedia as general web search.
- Never fabricates hardcoded search results.
- Rejects malformed provider result records missing URL or title while keeping valid items.
- Deduplicates normalized results by canonical URL.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from vayu_engine.research.search import (
    ResearchSecurityError,
    sanitize_html_text,
    validate_research_url,
)

PRESET_BUDGETS: dict[str, dict[str, int]] = {
    "quick": {"max_results": 2, "max_calls": 1},
    "standard": {"max_results": 4, "max_calls": 2},
    "deep": {"max_results": 6, "max_calls": 4},
}


@dataclass(frozen=True)
class SearchRequest:
    query: str
    preset: str = "standard"
    locale: str = "en"
    domain_filter: str = ""
    freshness_days: int | None = None
    limit: int = 4
    page: int = 1
    cancel: bool = False

    def effective_limit(self) -> int:
        cap = PRESET_BUDGETS.get(self.preset, PRESET_BUDGETS["standard"])["max_results"]
        return max(1, min(self.limit, cap, 10))


def canonicalize_url(raw_url: str) -> str:
    parsed = urllib.parse.urlparse((raw_url or "").strip())
    scheme = parsed.scheme.lower()
    netloc = (parsed.hostname or "").lower()
    path = parsed.path.rstrip("/") or "/"
    query = parsed.query
    return urllib.parse.urlunparse((scheme, netloc, path, "", query, ""))


def normalize_search_results(
    raw_items: list[dict[str, Any]], *, provider_name: str
) -> dict[str, Any]:
    """Validate, sanitize, and deduplicate raw search results.

    Drops malformed records missing a valid HTTPS URL or title while preserving valid items.
    """
    valid: list[dict[str, Any]] = []
    rejected = 0
    seen_urls: set[str] = set()
    now_iso = datetime.now(UTC).isoformat()

    for raw in raw_items or []:
        if not isinstance(raw, dict):
            rejected += 1
            continue
        title = sanitize_html_text(str(raw.get("title") or ""))
        raw_url = str(raw.get("url") or "").strip()
        if not title or not raw_url:
            rejected += 1
            continue
        try:
            validate_research_url(raw_url, resolve_dns=False)
        except ResearchSecurityError:
            rejected += 1
            continue
        canon = canonicalize_url(raw_url)
        if canon in seen_urls:
            continue
        seen_urls.add(canon)
        snippet = sanitize_html_text(str(raw.get("snippet") or raw.get("content") or ""))
        domain = (urllib.parse.urlparse(canon).hostname or "").lower()
        pub_date = str(raw.get("published_at") or raw.get("published_date") or raw.get("age") or now_iso)
        valid.append(
            {
                "title": title,
                "url": canon,
                "domain": domain,
                "snippet": snippet,
                "published_at": pub_date,
                "source_id": str(raw.get("source_id") or f"{provider_name}:{abs(hash(canon)) % 10**8}"),
                "provider": provider_name,
                "evidence_kind": "search_snippet",
                "trust_tier": "general_web" if provider_name in {"tavily", "brave"} else "public_encyclopedia",
            }
        )
    return {"items": valid, "rejected_malformed": rejected}


class SearchProvider(Protocol):
    provider_id: str
    scope: str

    def search(self, req: SearchRequest, *, api_key: str, timeout_seconds: float = 8.0) -> list[dict[str, Any]]:
        """Return normalized search records from one documented provider API."""
        ...


class TavilySearchAdapter:
    """Documented Tavily Search API adapter (https://api.tavily.com/search)."""

    ENDPOINT = "https://api.tavily.com/search"
    provider_id = "tavily"
    scope = "general_web"

    def search(self, req: SearchRequest, *, api_key: str, timeout_seconds: float = 8.0) -> list[dict[str, Any]]:
        validate_research_url(self.ENDPOINT)
        body = {
            "query": req.query,
            "max_results": req.effective_limit(),
            "search_depth": "advanced" if req.preset == "deep" else "basic",
            "include_domains": [req.domain_filter] if req.domain_filter else [],
        }
        request = urllib.request.Request(
            self.ENDPOINT,
            data=json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                "User-Agent": "VayuAssistant/0.4",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout_seconds) as resp:
                payload = json.loads(resp.read(131072).decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"tavily_http_{exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"tavily_network_{type(exc).__name__}") from None
        return normalize_search_results(payload.get("results") or [], provider_name="tavily")["items"]


class BraveSearchAdapter:
    """Documented Brave Web Search API adapter (https://api.search.brave.com/res/v1/web/search)."""

    ENDPOINT = "https://api.search.brave.com/res/v1/web/search"
    provider_id = "brave"
    scope = "general_web"

    def search(self, req: SearchRequest, *, api_key: str, timeout_seconds: float = 8.0) -> list[dict[str, Any]]:
        q = req.query
        if req.domain_filter:
            dom = req.domain_filter.strip().lower().removeprefix("https://").removeprefix("http://").strip("/")
            if dom and f"site:{dom}" not in q.lower():
                q = f"site:{dom} {q}"
        params: dict[str, str | int] = {
            "q": q,
            "count": req.effective_limit(),
            "offset": max(0, req.page - 1),
        }
        if req.freshness_days:
            params["freshness"] = "pd" if req.freshness_days <= 1 else "pw" if req.freshness_days <= 7 else "pm"
        url = f"{self.ENDPOINT}?{urllib.parse.urlencode(params)}"
        validate_research_url(url)
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/json",
                "X-Subscription-Token": api_key,
                "User-Agent": "VayuAssistant/0.4",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout_seconds) as resp:
                payload = json.loads(resp.read(131072).decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"brave_http_{exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"brave_network_{type(exc).__name__}") from None
        raw = payload.get("web", {}).get("results") or []
        mapped = [
            {
                "title": item.get("title"),
                "url": item.get("url"),
                "snippet": item.get("description"),
                "published_at": item.get("page_age"),
            }
            for item in raw
        ]
        return normalize_search_results(mapped, provider_name="brave")["items"]


def provider_capabilities(vault: Any = None) -> dict[str, Any]:
    """Return honest configured search provider scopes (never equates Wikipedia with web search)."""
    tavily_ready = bool(vault and vault.has_enabled_provider("tavily"))
    brave_ready = bool(vault and vault.has_enabled_provider("brave"))
    general_enabled = tavily_ready or brave_ready
    providers = [
        {
            "id": "wikipedia",
            "label": "Wikipedia MediaWiki API",
            "scope": "encyclopedia_only",
            "configured": True,
            "general_web_search": False,
            "notes": "Public encyclopedia lookup only; NOT general web search.",
        },
        {
            "id": "public_url_retriever",
            "label": "Public HTTPS Source Retriever",
            "scope": "direct_url_reader",
            "configured": True,
            "general_web_search": False,
            "notes": "Reads explicitly supplied public HTTPS HTML, text, JSON, and simple PDF documents with SSRF and size limits.",
        },
        {
            "id": "tavily",
            "label": "Tavily Web Search API",
            "scope": "general_web",
            "configured": tavily_ready,
            "general_web_search": True,
            "notes": (
                "A vault key is present. Authentication was not checked and no live search ran."
                if tavily_ready
                else "Not configured. Owner must add TAVILY_API_KEY in Settings -> Owner AI Vault."
            ),
        },
        {
            "id": "brave",
            "label": "Brave Web Search API",
            "scope": "general_web",
            "configured": brave_ready,
            "general_web_search": True,
            "notes": (
                "A vault key is present. Authentication was not checked and no live search ran."
                if brave_ready
                else "Not configured. Owner must add BRAVE_API_KEY in Settings -> Owner AI Vault."
            ),
        },
    ]
    return {
        "general_web_search_enabled": general_enabled,
        "active_scope": "general_web" if general_enabled else "encyclopedia_and_direct_url_only",
        "limitation_notice": (
            None
            if general_enabled
            else "General web search is not configured. Only Wikipedia encyclopedia search and direct public HTTPS URL retrieval are active."
        ),
        "presets": PRESET_BUDGETS,
        "providers": providers,
    }
