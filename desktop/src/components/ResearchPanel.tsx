import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Globe,
  Info,
  Link2,
  Pin,
  RefreshCw,
  ShieldCheck,
  Square,
  XCircle,
} from "lucide-react";
import { sessionAuthorization, sessionEpoch, sessionToken, vayuApi } from "../api/client";
import type {
  FetchedUrlResult,
  ResearchProviderCapabilities,
  ResearchResult,
} from "../types";

const FILTER_KEY = "vayu.research.filters.v1";
const ENGINE = import.meta.env.VITE_VAYU_ENGINE_URL || "http://127.0.0.1:8420";

function isAbort(err: unknown) {
  return (
    (err instanceof DOMException && err.name === "AbortError") ||
    (err instanceof Error && err.name === "AbortError")
  );
}

function sessionEnded() {
  return new DOMException("Session ended.", "AbortError");
}

function keepSession(epoch: number) {
  if (epoch !== sessionEpoch()) throw sessionEnded();
}

function redactResearchError(message: string, secret: string) {
  let text = message.replace(/Bearer\s+\S+/gi, "Bearer [redacted]");
  if (secret) text = text.split(secret).join("[redacted]");
  return text.replace(/\b[0-9a-f]{64}\b/gi, "[redacted]");
}

function explainResearchError(code: string, secret: string) {
  const safe = redactResearchError(code, secret);
  return safe === "sensitive_input"
    ? "That looks like a password, code or other secret, so Vayu didn’t use or save it."
    : safe === "origin_denied"
      ? "This Vayu window is not an allowed engine origin."
      : safe === "session_limit"
        ? "This engine already has the maximum number of signed-in sessions. Disconnect another session, then pair again."
        : safe.replaceAll("_", " ");
}

async function enginePost<T>(
  path: string,
  payload: unknown,
  signal: AbortSignal,
  timeoutMs: number,
): Promise<T> {
  const epoch = sessionEpoch();
  const credential = sessionToken();
  keepSession(epoch);
  const authorization = sessionAuthorization();
  const url = new URL(ENGINE);
  if (
    url.protocol !== "https:" &&
    !["localhost", "127.0.0.1"].includes(url.hostname)
  )
    throw new Error("HTTPS required for remote pairing.");
  const response = await fetch(ENGINE + path, {
    method: "POST",
    redirect: "error",
    cache: "no-store",
    signal: AbortSignal.any([signal, AbortSignal.timeout(timeoutMs)]),
    headers: {
      "Content-Type": "application/json",
      Authorization: authorization,
      "X-Vayu-Client-Version": "0.4.0",
    },
    body: JSON.stringify(payload),
  });
  keepSession(epoch);
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    keepSession(epoch);
    throw new Error(
      response.status === 401
        ? "Pair again with your engine key."
        : response.status === 426
          ? "Update Vayu to match this engine, then pair again."
          : explainResearchError(
              String(detail.detail || "Engine unavailable"),
              credential,
            ),
    );
  }
  const body = (await response.json()) as T;
  keepSession(epoch);
  return body;
}

async function queryResearch(
  payload: {
    query: string;
    preset: "quick" | "standard" | "deep";
    domain_filter: string;
    freshness_days?: number;
    limit: number;
  },
  signal: AbortSignal,
): Promise<ResearchResult> {
  return enginePost<ResearchResult>("/research/query", payload, signal, 60000);
}

async function fetchResearchUrl(
  target: string,
  signal: AbortSignal,
): Promise<FetchedUrlResult> {
  return enginePost<FetchedUrlResult>(
    "/research/fetch-url",
    { url: target },
    signal,
    30000,
  );
}

async function updateResearchSources(
  researchId: string,
  payload: { pin_ids?: string[]; exclude_ids?: string[] },
  signal: AbortSignal,
): Promise<ResearchResult> {
  return enginePost<ResearchResult>(
    `/research/${researchId}/sources`,
    payload,
    signal,
    30000,
  );
}

interface Props {
  initialQuery?: string;
  onNotice: (msg: string) => void;
}

export function ResearchPanel({ initialQuery = "", onNotice }: Props) {
  const [query, setQuery] = useState(initialQuery);
  const [preset, setPreset] = useState<"quick" | "standard" | "deep">("standard");
  const [domainFilter, setDomainFilter] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem(FILTER_KEY) || "{}").domainFilter || "";
    } catch {
      return "";
    }
  });
  const [freshnessDays, setFreshnessDays] = useState<string>(() => {
    try {
      return JSON.parse(sessionStorage.getItem(FILTER_KEY) || "{}").freshnessDays || "";
    } catch {
      return "";
    }
  });
  const [loading, setLoading] = useState(false);
  const [caps, setCaps] = useState<ResearchProviderCapabilities | null>(null);
  const [result, setResult] = useState<ResearchResult | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(true);
  const [pinnedIds, setPinnedIds] = useState<string[]>([]);
  const [excludedIds, setExcludedIds] = useState<string[]>([]);
  const [directUrl, setDirectUrl] = useState("");
  const [fetchedDoc, setFetchedDoc] = useState<FetchedUrlResult | null>(null);
  const [fetchingUrl, setFetchingUrl] = useState(false);
  const searchGen = useRef(0);
  const searchAbort = useRef<AbortController | null>(null);
  const fetchGen = useRef(0);
  const fetchAbort = useRef<AbortController | null>(null);
  const synthGen = useRef(0);
  const synthAbort = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      searchGen.current += 1;
      fetchGen.current += 1;
      synthGen.current += 1;
      searchAbort.current?.abort();
      fetchAbort.current?.abort();
      synthAbort.current?.abort();
    };
  }, []);

  useEffect(() => {
    const stop = () => cancelActive();
    window.addEventListener("vayu-stop", stop);
    return () => window.removeEventListener("vayu-stop", stop);
  });

  useEffect(() => {
    if (initialQuery) setQuery(initialQuery);
  }, [initialQuery]);

  useEffect(() => {
    vayuApi.researchProviders().then(setCaps).catch(() => {});
  }, []);

  useEffect(() => {
    try {
      sessionStorage.setItem(FILTER_KEY, JSON.stringify({ domainFilter, freshnessDays }));
    } catch {
      // sessionStorage unavailable
    }
  }, [domainFilter, freshnessDays]);

  async function runSearch(e: React.FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (!q || loading) return;
    searchAbort.current?.abort();
    if (synthAbort.current) {
      synthGen.current += 1;
      synthAbort.current.abort();
      synthAbort.current = null;
    }
    const gen = ++searchGen.current;
    const abort = new AbortController();
    searchAbort.current = abort;
    setLoading(true);
    try {
      const res = await queryResearch(
        {
          query: q,
          preset,
          domain_filter: domainFilter.trim(),
          ...(freshnessDays ? { freshness_days: Number(freshnessDays) } : {}),
          limit: preset === "quick" ? 2 : preset === "deep" ? 6 : 4,
        },
        abort.signal,
      );
      if (gen !== searchGen.current || abort.signal.aborted) return;
      setResult(res);
      setPinnedIds(res.pinned_source_ids || []);
      setExcludedIds(res.excluded_source_ids || []);
      setDrawerOpen(true);
      if (res.status === "unavailable") {
        onNotice("Search provider unavailable. No fabricated answer generated.");
      }
    } catch (err) {
      if (gen !== searchGen.current || abort.signal.aborted || isAbort(err)) return;
      onNotice(err instanceof Error ? err.message : "Research query failed.");
    } finally {
      if (gen === searchGen.current) {
        searchAbort.current = null;
        setLoading(false);
      }
    }
  }

  async function resynthesize(nextPinned: string[], nextExcluded: string[]) {
    if (!result || searchAbort.current) return;
    synthAbort.current?.abort();
    const gen = ++synthGen.current;
    const abort = new AbortController();
    synthAbort.current = abort;
    try {
      const updated = await updateResearchSources(
        result.research_id,
        {
          pin_ids: nextPinned,
          exclude_ids: nextExcluded,
        },
        abort.signal,
      );
      if (gen !== synthGen.current || abort.signal.aborted || searchAbort.current) return;
      setResult(updated);
      setPinnedIds(updated.pinned_source_ids || nextPinned);
      setExcludedIds(updated.excluded_source_ids || nextExcluded);
      onNotice(`Re-synthesized answer (revision ${updated.revision_id || 2}).`);
    } catch (err) {
      if (gen !== synthGen.current || abort.signal.aborted || isAbort(err)) return;
      onNotice(err instanceof Error ? err.message : "Could not re-synthesize.");
    } finally {
      if (gen === synthGen.current) synthAbort.current = null;
    }
  }

  async function handleFetchUrl(e: React.FormEvent) {
    e.preventDefault();
    const u = directUrl.trim();
    if (!u || fetchingUrl) return;
    fetchAbort.current?.abort();
    const gen = ++fetchGen.current;
    const abort = new AbortController();
    fetchAbort.current = abort;
    setFetchingUrl(true);
    try {
      const doc = await fetchResearchUrl(u, abort.signal);
      if (gen !== fetchGen.current || abort.signal.aborted) return;
      setFetchedDoc(doc);
    } catch (err) {
      if (gen !== fetchGen.current || abort.signal.aborted || isAbort(err)) return;
      onNotice(err instanceof Error ? err.message : "URL fetch blocked or failed.");
    } finally {
      if (gen === fetchGen.current) {
        fetchAbort.current = null;
        setFetchingUrl(false);
      }
    }
  }

  function cancelActive() {
    // Agent B stores a running research record before provider work, but
    // /research/query still returns the id only when the request finishes.
    // This wait has no in-flight id. Abort the desktop request and ignore a late
    // result. Do not post /research/{id}/cancel without that id.
    const stoppedSearch = !!searchAbort.current;
    const stoppedFetch = !!fetchAbort.current;
    const stoppedSynth = !!synthAbort.current;
    if (!stoppedSearch && !stoppedFetch && !stoppedSynth) return;
    if (stoppedSearch) {
      searchGen.current += 1;
      searchAbort.current?.abort();
      searchAbort.current = null;
      setLoading(false);
    }
    if (stoppedFetch) {
      fetchGen.current += 1;
      fetchAbort.current?.abort();
      fetchAbort.current = null;
      setFetchingUrl(false);
    }
    if (stoppedSynth) {
      synthGen.current += 1;
      synthAbort.current?.abort();
      synthAbort.current = null;
    }
    onNotice("Stopped waiting. A late result will be ignored.");
  }

  return (
    <section className="vayu-card research-panel" aria-label="Grounded Research">
      <div className="row" style={{ marginBottom: 4 }}>
        <Globe aria-hidden="true" />
        <h2 style={{ margin: 0 }}>Grounded live research</h2>
        <span className="grow" />
        <span className="badge">SSRF-guarded · HTTPS only</span>
      </div>

      {caps && (
        <div className="review-box" role="status" aria-label="Search provider availability">
          <div className="row">
            <Info aria-hidden="true" />
            <strong>
              {caps.general_web_search_enabled
                ? "General web search enabled"
                : "General web search: not configured"}
            </strong>
            <span className="badge">{caps.active_scope.replaceAll("_", " ")}</span>
          </div>
          {caps.limitation_notice && (
            <div className="vayu-muted" style={{ fontSize: 12, marginTop: 4 }}>
              {caps.limitation_notice}
            </div>
          )}
        </div>
      )}

      <form onSubmit={runSearch} className="research-form">
        <div className="row">
          <input
            type="search"
            aria-label="Research query"
            placeholder="Search verified sources (e.g. Python programming language)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            required
            style={{ flex: 1 }}
          />
          <select
            aria-label="Research preset"
            value={preset}
            onChange={(e) => setPreset(e.target.value as "quick" | "standard" | "deep")}
          >
            <option value="quick">Quick (2)</option>
            <option value="standard">Standard (4)</option>
            <option value="deep">Deep (outline)</option>
          </select>
          <input
            type="text"
            aria-label="Domain filter"
            placeholder="Domain (e.g. wikipedia.org)"
            value={domainFilter}
            onChange={(e) => setDomainFilter(e.target.value)}
            style={{ width: 165 }}
          />
          <select
            aria-label="Freshness filter"
            value={freshnessDays}
            onChange={(e) => setFreshnessDays(e.target.value)}
          >
            <option value="">Any date</option>
            <option value="30">Last 30 days</option>
            <option value="365">Last year</option>
          </select>
          <button type="submit" className="primary" disabled={loading}>
            Search
          </button>
          {loading && (
            <button type="button" onClick={cancelActive}>
              <Square aria-hidden="true" /> Cancel
            </button>
          )}
        </div>
      </form>

      <form onSubmit={handleFetchUrl} className="research-form" style={{ marginTop: 4 }}>
        <div className="row">
          <Link2 aria-hidden="true" />
          <input
            type="url"
            aria-label="Public HTTPS URL"
            placeholder="Or read a public HTTPS doc URL directly (e.g. https://docs.python.org/3/)"
            value={directUrl}
            onChange={(e) => setDirectUrl(e.target.value)}
            style={{ flex: 1 }}
          />
          <button type="submit" disabled={fetchingUrl || !directUrl.trim()}>
            {fetchingUrl ? "Reading…" : "Read URL"}
          </button>
        </div>
      </form>

      {fetchedDoc && (
        <div className="review-box" aria-label="Retrieved URL preview">
          <div className="row">
            <strong>{fetchedDoc.title || fetchedDoc.url}</strong>
            <span className="badge">{fetchedDoc.retrieval_status}</span>
            <span className="grow" />
            <button type="button" onClick={() => setFetchedDoc(null)}>
              Close
            </button>
          </div>
          {fetchedDoc.error ? (
            <p className="vayu-muted">{fetchedDoc.error}</p>
          ) : (
            <p className="vayu-muted">{(fetchedDoc.main_text || "").slice(0, 320)}…</p>
          )}
        </div>
      )}

      {result && (
        <div className="research-results" style={{ marginTop: 10 }}>
          <div className="review-box">
            <div className="row">
              {result.answer.grounded ? (
                <ShieldCheck aria-hidden="true" />
              ) : (
                <AlertTriangle aria-hidden="true" />
              )}
              <strong>Answer</strong>
              <span className="badge">{result.status}</span>
              <span className="badge">rev {result.revision_id || 1}</span>
              {result.cached && <span className="badge">cached</span>}
              {result.conflict_detected && <span className="badge">conflict detected</span>}
            </div>
            <p>{result.answer.text}</p>
            {result.outline && result.outline.length > 0 && (
              <div className="vayu-muted" style={{ fontSize: 12 }}>
                <strong>Outline:</strong> {result.outline.join(" · ")}
              </div>
            )}
            {result.uncertainty_note && (
              <p className="vayu-muted">
                <strong>Note:</strong> {result.uncertainty_note}
              </p>
            )}
          </div>

          <div className="row" style={{ marginTop: 12 }}>
            <h3 style={{ margin: 0 }}>
              Retrieved evidence ({result.evidence.length})
            </h3>
            <span className="grow" />
            <button
              type="button"
              aria-expanded={drawerOpen}
              onClick={() => setDrawerOpen((v) => !v)}
            >
              {drawerOpen ? <ChevronUp aria-hidden="true" /> : <ChevronDown aria-hidden="true" />}
              {drawerOpen ? "Hide evidence drawer" : "Show evidence drawer"}
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={() => void resynthesize(pinnedIds, excludedIds)}
            >
              <RefreshCw aria-hidden="true" /> Re-synthesize
            </button>
          </div>

          {drawerOpen && (
            result.evidence.length === 0 ? (
              <p className="vayu-muted">No verified citations returned.</p>
            ) : (
              <div className="evidence-list" aria-label="Evidence drawer">
                {result.evidence.map((ev, idx) => {
                  const sid = ev.source_id || String(idx);
                  const isPinned = pinnedIds.includes(sid);
                  const isExcluded = excludedIds.includes(sid);
                  return (
                    <article
                      key={`${sid}-${idx}`}
                      className="review-box"
                      style={{ opacity: isExcluded ? 0.55 : 1 }}
                    >
                      <div className="row">
                        <strong>{ev.title}</strong>
                        <span className="grow" />
                        <span className="badge">{ev.domain}</span>
                        {ev.retrieval_status === "opened" && <span className="badge">opened</span>}
                        {isPinned && <span className="badge">pinned</span>}
                        {isExcluded && <span className="badge">excluded</span>}
                        {ev.quarantined && <span className="badge">quarantined</span>}
                      </div>
                      <p className="vayu-muted">{ev.snippet}</p>
                      <div className="row" style={{ fontSize: 12 }}>
                        <span>Published: {new Date(ev.published_at).toLocaleDateString()}</span>
                        {ev.retrieved_at && (
                          <span>Opened: {new Date(ev.retrieved_at).toLocaleString()}</span>
                        )}
                        <button
                          type="button"
                          onClick={() => {
                            const nextP = isPinned
                              ? pinnedIds.filter((x) => x !== sid)
                              : [...pinnedIds, sid];
                            const nextE = excludedIds.filter((x) => x !== sid);
                            setPinnedIds(nextP);
                            setExcludedIds(nextE);
                          }}
                        >
                          <Pin aria-hidden="true" /> {isPinned ? "Unpin" : "Pin"}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            const nextE = isExcluded
                              ? excludedIds.filter((x) => x !== sid)
                              : [...excludedIds, sid];
                            const nextP = pinnedIds.filter((x) => x !== sid);
                            setExcludedIds(nextE);
                            setPinnedIds(nextP);
                          }}
                        >
                          <XCircle aria-hidden="true" /> {isExcluded ? "Include" : "Exclude"}
                        </button>
                        <span className="grow" />
                        <a href={ev.url} target="_blank" rel="noreferrer">
                          Source <ExternalLink aria-hidden="true" />
                        </a>
                      </div>
                    </article>
                  );
                })}
              </div>
            )
          )}
        </div>
      )}
    </section>
  );
}
