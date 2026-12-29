import { useEffect, useState } from "react";
import { AlertTriangle, ExternalLink, Globe, ShieldCheck, Square } from "lucide-react";
import { vayuApi } from "../api/client";
import type { ResearchResult } from "../types";

const FILTER_KEY = "vayu.research.filters.v1";

interface Props {
  initialQuery?: string;
  onNotice: (msg: string) => void;
}

export function ResearchPanel({ initialQuery = "", onNotice }: Props) {
  const [query, setQuery] = useState(initialQuery);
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
  const [result, setResult] = useState<ResearchResult | null>(null);
  const [activeId, setActiveId] = useState<string | null>(null);

  useEffect(() => {
    if (initialQuery) setQuery(initialQuery);
  }, [initialQuery]);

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
    setLoading(true);
    try {
      const res = await vayuApi.researchQuery({
        query: q,
        domain_filter: domainFilter.trim(),
        ...(freshnessDays ? { freshness_days: Number(freshnessDays) } : {}),
        limit: 4,
      });
      setResult(res);
      setActiveId(res.research_id);
      if (res.status === "unavailable") {
        onNotice("Search provider unavailable. No fabricated answer generated.");
      }
    } catch (err) {
      onNotice(err instanceof Error ? err.message : "Research query failed.");
    } finally {
      setLoading(false);
    }
  }

  async function cancelActive() {
    if (!activeId) return;
    try {
      await vayuApi.cancelResearch(activeId);
      setResult((prev) => (prev ? { ...prev, status: "cancelled" } : prev));
      onNotice("Research query cancelled.");
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="vayu-card research-panel" aria-label="Grounded Research">
      <div className="row" style={{ marginBottom: 8 }}>
        <Globe aria-hidden="true" />
        <h2 style={{ margin: 0 }}>Grounded live research</h2>
        <span className="grow" />
        <span className="badge">SSRF-guarded · HTTPS only</span>
      </div>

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
          <input
            type="text"
            aria-label="Domain filter"
            placeholder="Domain (e.g. wikipedia.org)"
            value={domainFilter}
            onChange={(e) => setDomainFilter(e.target.value)}
            style={{ width: 170 }}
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
          {loading ? (
            <button type="button" onClick={cancelActive}>
              <Square aria-hidden="true" /> Cancel
            </button>
          ) : (
            <button type="submit" className="primary">
              Search
            </button>
          )}
        </div>
      </form>

      {result && (
        <div className="research-results" style={{ marginTop: 14 }}>
          <div className="review-box">
            <div className="row">
              {result.answer.grounded ? (
                <ShieldCheck aria-hidden="true" />
              ) : (
                <AlertTriangle aria-hidden="true" />
              )}
              <strong>Answer</strong>
              <span className="badge">{result.status}</span>
              {result.cached && <span className="badge">cached</span>}
              {result.conflict_detected && <span className="badge">conflict detected</span>}
            </div>
            <p>{result.answer.text}</p>
            {result.uncertainty_note && (
              <p className="vayu-muted">
                <strong>Note:</strong> {result.uncertainty_note}
              </p>
            )}
          </div>

          <h3 style={{ marginTop: 14 }}>
            Retrieved evidence ({result.evidence.length})
          </h3>
          {result.evidence.length === 0 ? (
            <p className="vayu-muted">No verified citations returned.</p>
          ) : (
            <div className="evidence-list">
              {result.evidence.map((ev, idx) => (
                <article key={`${ev.source_id}-${idx}`} className="review-box">
                  <div className="row">
                    <strong>{ev.title}</strong>
                    <span className="grow" />
                    <span className="badge">{ev.domain}</span>
                    {ev.quarantined && <span className="badge">quarantined</span>}
                  </div>
                  <p className="vayu-muted">{ev.snippet}</p>
                  <div className="row" style={{ fontSize: 12 }}>
                    <span>Published: {new Date(ev.published_at).toLocaleDateString()}</span>
                    <span className="grow" />
                    <a href={ev.url} target="_blank" rel="noreferrer">
                      Source <ExternalLink aria-hidden="true" />
                    </a>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
