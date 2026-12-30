import { useEffect, useState } from "react";
import { KeyRound, Lock, RefreshCw, ShieldAlert, Trash2 } from "lucide-react";
import { vayuApi } from "../api/client";
import type {
  CredentialImpact,
  CredentialMetadata,
  ModelSpec,
  SessionMe,
  UsageSummary,
} from "../types";

interface Props {
  session: SessionMe;
  onSessionRefresh: () => Promise<void>;
  onNotice: (msg: string) => void;
}

export function OwnerAdminPanel({ session, onSessionRefresh, onNotice }: Props) {
  const [reauthKey, setReauthKey] = useState("");
  const [creds, setCreds] = useState<CredentialMetadata[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [search, setSearch] = useState("");
  const [providerFilter, setProviderFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [provider, setProvider] = useState("openai");
  const [label, setLabel] = useState("");
  const [secretValue, setSecretValue] = useState("");
  const [projectGroup, setProjectGroup] = useState("default");
  const [impact, setImpact] = useState<CredentialImpact | null>(null);
  const [catalog, setCatalog] = useState<ModelSpec[]>([]);
  const [usage, setUsage] = useState<UsageSummary | null>(null);
  const [monthlyLimit, setMonthlyLimit] = useState("25");
  const [perTaskLimit, setPerTaskLimit] = useState("0.5");
  const [auditEvents, setAuditEvents] = useState<
    Array<{ audit_id: string; timestamp: string; action: string; detail: string }>
  >([]);
  const [rotatingId, setRotatingId] = useState<string | null>(null);
  const [rotateSecret, setRotateSecret] = useState("");
  const [rotateVersion, setRotateVersion] = useState(1);

  const limit = 10;

  async function refreshAll(nextOffset = offset) {
    try {
      const [page, cat, u, aud] = await Promise.all([
        vayuApi.ownerListCredentials({
          q: search,
          provider: providerFilter,
          status: statusFilter,
          offset: nextOffset,
          limit,
        }),
        vayuApi.ownerGetCatalog(),
        vayuApi.ownerGetUsage(),
        vayuApi.ownerGetAudit(),
      ]);
      setCreds(page.items);
      setTotal(page.total);
      setCatalog(cat);
      setUsage(u);
      setMonthlyLimit(String(u.budget.monthly_limit_usd));
      setPerTaskLimit(String(u.budget.per_task_limit_usd));
      setAuditEvents(aud.vault_events.slice(0, 12));
    } catch (err) {
      onNotice(err instanceof Error ? err.message : "Failed to load owner vault.");
    }
  }

  useEffect(() => {
    if (session.role === "owner") {
      void refreshAll(0);
    }
  }, [session.role, providerFilter, statusFilter]);

  if (session.role !== "owner") {
    return null;
  }

  async function handleReauth(e: React.FormEvent) {
    e.preventDefault();
    const val = reauthKey;
    setReauthKey("");
    try {
      await vayuApi.ownerReauth(val);
      await onSessionRefresh();
      onNotice("Owner re-authentication verified.");
    } catch (err) {
      onNotice(err instanceof Error ? err.message : "Re-authentication failed.");
    }
  }

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    const secret = secretValue;
    setSecretValue("");
    try {
      await vayuApi.ownerAddCredential({
        provider,
        label: label.trim(),
        secret_value: secret,
        project_group: projectGroup.trim() || "default",
      });
      setLabel("");
      setProjectGroup("default");
      onNotice("Credential saved securely (write-only; raw value cleared from browser).");
      await refreshAll(0);
      setOffset(0);
    } catch (err) {
      onNotice(err instanceof Error ? err.message : "Could not add credential.");
    }
  }

  async function handleRotateSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!rotatingId) return;
    const nextSec = rotateSecret;
    setRotateSecret("");
    try {
      await vayuApi.ownerRotateCredential(rotatingId, {
        new_secret_value: nextSec,
        expected_version: rotateVersion,
        overlap_seconds: 300,
      });
      setRotatingId(null);
      onNotice("Credential rotated with 300s overlap.");
      await refreshAll();
    } catch (err) {
      onNotice(err instanceof Error ? err.message : "Rotation failed.");
    }
  }

  return (
    <div className="owner-vault" aria-label="Owner AI Vault">
      <div className="review-box">
        <div className="row">
          <KeyRound aria-hidden="true" />
          <strong>Owner AI Vault (Owner-Only)</strong>
          <span className="grow" />
          <span className="badge">
            {session.reauth_fresh ? `Reauth fresh (${session.reauth_expires_in}s)` : "Reauth required"}
          </span>
        </div>
        <p className="vayu-muted">
          Write-only encrypted credential registry. Raw API keys are never returned by the server,
          stored in localStorage, or exposed to the assistant chat.
        </p>

        {!session.reauth_fresh && (
          <form className="row" onSubmit={handleReauth} style={{ marginTop: 8 }}>
            <Lock aria-hidden="true" />
            <input
              type="password"
              aria-label="Owner re-authentication key"
              autoComplete="off"
              placeholder="Owner pairing key to re-authenticate"
              value={reauthKey}
              onChange={(e) => setReauthKey(e.target.value)}
              required
            />
            <button type="submit" className="primary">
              Re-authenticate
            </button>
          </form>
        )}
      </div>

      <h3>Add provider credential (write-only)</h3>
      <form className="vault-form" onSubmit={handleAdd}>
        <div className="row">
          <select
            aria-label="Vault provider"
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
          >
            <option value="openai">OpenAI</option>
            <option value="openai_compatible">OpenAI-compatible</option>
            <option value="gemini">Gemini</option>
            <option value="anthropic">Anthropic</option>
            <option value="openrouter">OpenRouter</option>
            <option value="nvidia">NVIDIA NIM</option>
            <option value="tavily">Tavily Search</option>
            <option value="brave">Brave Search</option>
            <option value="custom">Custom</option>
          </select>
          <input
            type="text"
            aria-label="Credential label"
            placeholder="Label (e.g. Prod Key 1)"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            required
          />
          <input
            type="text"
            aria-label="Project group"
            placeholder="Project group"
            value={projectGroup}
            onChange={(e) => setProjectGroup(e.target.value)}
          />
        </div>
        <div className="row" style={{ marginTop: 8 }}>
          <input
            type="password"
            aria-label="API secret value"
            autoComplete="new-password"
            placeholder="Paste API key (cleared on submit or cancel)"
            value={secretValue}
            onChange={(e) => setSecretValue(e.target.value)}
            required
            style={{ flex: 1 }}
          />
          <button type="submit" className="primary" disabled={!session.reauth_fresh}>
            Save credential
          </button>
          {secretValue && (
            <button type="button" onClick={() => setSecretValue("")}>
              Clear
            </button>
          )}
        </div>
      </form>

      <div className="row" style={{ marginTop: 16 }}>
        <h3 style={{ margin: 0 }}>Stored credentials ({total})</h3>
        <span className="grow" />
        <input
          type="search"
          aria-label="Search vault credentials"
          placeholder="Search label/group"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          aria-label="Filter vault provider"
          value={providerFilter}
          onChange={(e) => setProviderFilter(e.target.value)}
        >
          <option value="">All providers</option>
          <option value="openai">OpenAI</option>
          <option value="gemini">Gemini</option>
          <option value="anthropic">Anthropic</option>
          <option value="openrouter">OpenRouter</option>
          <option value="nvidia">NVIDIA NIM</option>
          <option value="custom">Custom</option>
        </select>
        <select
          aria-label="Filter vault status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="">All statuses</option>
          <option value="enabled">Enabled</option>
          <option value="disabled">Disabled</option>
          <option value="revoked">Revoked</option>
        </select>
        <button
          type="button"
          onClick={() => {
            setOffset(0);
            void refreshAll(0);
          }}
        >
          <RefreshCw aria-hidden="true" /> Refresh
        </button>
      </div>

      {creds.length === 0 ? (
        <p className="vayu-muted">No credentials match the current filter.</p>
      ) : (
        <div className="vault-list">
          {creds.map((c) => (
            <div key={c.credential_id} className="setting-row">
              <div>
                <strong>
                  {c.label} <span className="badge">{c.provider}</span>{" "}
                  <span className="badge">{c.status}</span>
                </strong>
                <div className="vayu-muted">
                  Hint: {c.masked_hint} · Group: {c.project_group} · v{c.version}
                  {c.reentry_required ? " · Re-entry required" : ""}
                </div>
              </div>
              <div className="row">
                <button
                  type="button"
                  onClick={async () => {
                    const res = await vayuApi.ownerTestCredential(c.credential_id);
                    onNotice(res.message);
                  }}
                >
                  Test
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    setImpact(await vayuApi.ownerCredentialImpact(c.credential_id));
                  }}
                >
                  Impact
                </button>
                <button
                  type="button"
                  disabled={!session.reauth_fresh}
                  onClick={() => {
                    setRotatingId(c.credential_id);
                    setRotateVersion(c.version);
                    setRotateSecret("");
                  }}
                >
                  Rotate
                </button>
                <button
                  type="button"
                  disabled={!session.reauth_fresh || c.status === "revoked"}
                  onClick={async () => {
                    const next = c.status === "enabled" ? "disabled" : "enabled";
                    await vayuApi.ownerSetCredentialStatus(c.credential_id, next, c.version);
                    onNotice(`Credential ${next}.`);
                    await refreshAll();
                  }}
                >
                  {c.status === "enabled" ? "Disable" : "Enable"}
                </button>
                <button
                  type="button"
                  aria-label={`Revoke ${c.label}`}
                  disabled={!session.reauth_fresh}
                  onClick={async () => {
                    if (confirm(`Revoke and remove '${c.label}' immediately?`)) {
                      await vayuApi.ownerDeleteCredential(c.credential_id);
                      onNotice("Credential revoked and deleted immediately.");
                      setImpact(null);
                      await refreshAll();
                    }
                  }}
                >
                  <Trash2 aria-hidden="true" /> Revoke
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {total > limit && (
        <div className="row" style={{ marginTop: 8 }}>
          <button
            type="button"
            disabled={offset === 0}
            onClick={() => {
              const next = Math.max(0, offset - limit);
              setOffset(next);
              void refreshAll(next);
            }}
          >
            Previous
          </button>
          <span className="vayu-muted">
            Showing {offset + 1}–{Math.min(offset + limit, total)} of {total}
          </span>
          <button
            type="button"
            disabled={offset + limit >= total}
            onClick={() => {
              const next = offset + limit;
              setOffset(next);
              void refreshAll(next);
            }}
          >
            Next
          </button>
        </div>
      )}

      {rotatingId && (
        <form className="review-box" onSubmit={handleRotateSubmit} style={{ marginTop: 12 }}>
          <strong>Rotate credential (v{rotateVersion} → v{rotateVersion + 1})</strong>
          <div className="row" style={{ marginTop: 8 }}>
            <input
              type="password"
              aria-label="New rotated secret"
              autoComplete="new-password"
              placeholder="New secret value"
              value={rotateSecret}
              onChange={(e) => setRotateSecret(e.target.value)}
              required
              style={{ flex: 1 }}
            />
            <button type="submit" className="primary">
              Apply rotation
            </button>
            <button
              type="button"
              onClick={() => {
                setRotateSecret("");
                setRotatingId(null);
              }}
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {impact && (
        <div className="review-box" style={{ marginTop: 12 }}>
          <div className="row">
            <ShieldAlert aria-hidden="true" />
            <strong>Impact preview ({impact.provider})</strong>
            <span className="grow" />
            <button type="button" onClick={() => setImpact(null)}>
              Close
            </button>
          </div>
          <p className="vayu-muted">{impact.warning}</p>
        </div>
      )}

      <h3 style={{ marginTop: 20 }}>Model catalog</h3>
      <div className="vault-list">
        {catalog.map((m) => (
          <div key={m.model_id} className="setting-row">
            <div>
              <strong>{m.label}</strong>{" "}
              <span className="badge">{m.configured ? "configured" : "not configured"}</span>{" "}
              <span className="badge">{m.egress}</span>
              <div className="vayu-muted">
                {m.model_id} · {m.capabilities.join(", ")}
              </div>
            </div>
            <input
              type="checkbox"
              aria-label={`Enable model ${m.model_id}`}
              checked={Boolean(m.enabled)}
              disabled={!session.reauth_fresh || m.model_id === "vayu-local-rules-v1"}
              onChange={async (e) => {
                try {
                  await vayuApi.ownerToggleModel(m.model_id, e.target.checked);
                  await refreshAll();
                } catch (err) {
                  onNotice(err instanceof Error ? err.message : "Could not toggle model.");
                }
              }}
            />
          </div>
        ))}
      </div>

      {usage && (
        <>
          <h3 style={{ marginTop: 20 }}>Spend oversight (estimated)</h3>
          <div className="setting-row">
            <div>
              <strong>
                ${usage.estimated_spend_usd.toFixed(4)} / ${usage.budget.monthly_limit_usd.toFixed(2)}{" "}
                <span className="badge">estimate</span>
              </strong>
              <div className="vayu-muted">
                {usage.estimated_tokens} tokens · {usage.utilization_pct}% utilized · Hard stop:{" "}
                {usage.budget.hard_stop ? "on" : "off"}
              </div>
            </div>
            <div className="row">
              <input
                type="number"
                aria-label="Monthly budget USD"
                value={monthlyLimit}
                min={0}
                step={1}
                onChange={(e) => setMonthlyLimit(e.target.value)}
                style={{ width: 90 }}
              />
              <input
                type="number"
                aria-label="Per task budget USD"
                value={perTaskLimit}
                min={0}
                step={0.1}
                onChange={(e) => setPerTaskLimit(e.target.value)}
                style={{ width: 90 }}
              />
              <button
                type="button"
                disabled={!session.reauth_fresh}
                onClick={async () => {
                  await vayuApi.ownerUpdateBudget({
                    monthly_limit_usd: Number(monthlyLimit),
                    per_task_limit_usd: Number(perTaskLimit),
                  });
                  onNotice("Budget caps updated.");
                  await refreshAll();
                }}
              >
                Update caps
              </button>
            </div>
          </div>
        </>
      )}

      {auditEvents.length > 0 && (
        <>
          <h3 style={{ marginTop: 20 }}>Sanitized vault audit</h3>
          <div className="vault-list">
            {auditEvents.map((ev) => (
              <div key={ev.audit_id} className="vayu-muted" style={{ fontSize: 12, padding: "4px 0" }}>
                <code>{ev.action}</code> — {ev.detail} ({new Date(ev.timestamp).toLocaleTimeString()})
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
