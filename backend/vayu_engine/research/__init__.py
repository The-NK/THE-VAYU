"""Grounded live research engine with SSRF, XSS, and prompt-injection guards."""

from vayu_engine.research.search import (
    ResearchEngine,
    ResearchSecurityError,
    WikipediaLiveSearchProvider,
    detect_prompt_injection,
    sanitize_html_text,
    validate_research_url,
)

__all__ = [
    "ResearchEngine",
    "ResearchSecurityError",
    "WikipediaLiveSearchProvider",
    "detect_prompt_injection",
    "sanitize_html_text",
    "validate_research_url",
]
