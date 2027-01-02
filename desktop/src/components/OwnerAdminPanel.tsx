import { useEffect, useRef, useState } from "react";
import { KeyRound, Lock, RefreshCw, ShieldAlert, Trash2 } from "lucide-react";
import { vayuApi } from "../api/client";
import { fillCopy, formatDisplayTime, type Copy, type DisplayLocale } from "../i18n";
import type {
  CredentialImpact,
  CredentialMetadata,
  ModelSpec,
  SessionMe,
  UsageSummary,
} from "../types";

interface Props {
  copy: Copy;
  session: SessionMe;
  locale: DisplayLocale;
  onSessionRefresh: () => Promise<void>;
  onNotice: (msg: string) => void;
}

function credentialState(credential: CredentialMetadata, copy: Copy) {
  if (credential.status === "revoked") return copy.credentialRevokedState;
  if (credential.status === "disabled") return copy.credentialDisabledState;
  if (credential.health === "expired") return copy.credentialExpired;
  if (credential.health === "limited") return copy.credentialLimited;
  if (credential.health === "invalid" || credential.reentry_required) return copy.credentialInvalid;
  if (credential.health === "untested" || !credential.has_secret) return copy.credentialUntested;
  return copy.credentialHealthy;
}

export function OwnerAdminPanel({ copy, session, locale, onSessionRefresh, onNotice }: Props) {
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
  const [saveFailed, setSaveFailed] = useState(false);
  const [actionRetry, setActionRetry] = useState<null | (() => Promise<void>)>(null);
  const [auditEvents, setAuditEvents] = useState<
    Array<{ audit_id: string; timestamp: string; action: string; detail: string }>
  >([]);
  const [rotatingId, setRotatingId] = useState<string | null>(null);
  const [rotateSecret, setRotateSecret] = useState("");
  const [rotateVersion, setRotateVersion] = useState(1);
  const [loadState, setLoadState] = useState<"pending" | "ready" | "failed">("pending");
  const [advanced, setAdvanced] = useState(false);

  const limit = 10;
  const refreshGeneration = useRef(0);

  async function refreshAll(nextOffset = offset) {
    const generation = ++refreshGeneration.current;
    setLoadState("pending");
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
      if (generation !== refreshGeneration.current) return;
      if (!Array.isArray(page?.items) || !Array.isArray(cat) || !u?.budget || !Array.isArray(aud?.vault_events)) {
        throw new Error(copy.vaultLoadFailed);
      }
      setCreds(page.items);
      setTotal(page.total);
      setCatalog(cat);
      setUsage(u);
      setMonthlyLimit(String(u.budget.monthly_limit_usd));
      setPerTaskLimit(String(u.budget.per_task_limit_usd));
      setAuditEvents(aud.vault_events.slice(0, 12));
      setLoadState("ready");
    } catch (err) {
      if (generation !== refreshGeneration.current) return;
      setLoadState("failed");
      onNotice(err instanceof Error ? err.message : copy.vaultLoadFailed);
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
      onNotice(copy.reauthVerified);
    } catch (err) {
      onNotice(err instanceof Error ? err.message : copy.reauthFailed);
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
      setSaveFailed(false);
      onNotice(copy.credentialSaved);
      await refreshAll(0);
      setOffset(0);
    } catch (err) {
      setSaveFailed(true);
      onNotice(err instanceof Error ? err.message : copy.couldNotAddCredential);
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
      onNotice(copy.rotatedOverlap);
      await refreshAll();
    } catch (err) {
      onNotice(err instanceof Error ? err.message : copy.rotationFailed);
    }
  }

  return (
    <div className="owner-vault" aria-label={copy.settingsOwner}>
      <p className="vayu-muted" role="status">
        {loadState === "pending" ? copy.vaultLoading : loadState === "failed" ? copy.vaultLoadFailed : copy.vaultLoaded}
      </p>
      <div className="review-box">
        <div className="row">
          <KeyRound aria-hidden="true" />
          <strong>{copy.vaultTitle}</strong>
          <span className="grow" />
          <span className="badge">
            {session.reauth_fresh
              ? fillCopy(copy.reauthFresh, { seconds: session.reauth_expires_in ?? 0 })
              : copy.reauthRequired}
          </span>
        </div>
        <p className="vayu-muted">{copy.vaultHelp}</p>

        {!session.reauth_fresh && (
          <form className="row" onSubmit={handleReauth} style={{ marginTop: 8 }}>
            <Lock aria-hidden="true" />
            <input
              type="password"
              aria-label={copy.reauthKeyLabel}
              autoComplete="off"
              placeholder={copy.reauthPlaceholder}
              value={reauthKey}
              onChange={(e) => setReauthKey(e.target.value)}
              required
            />
            <button type="submit" className="primary">
              {copy.reauthenticate}
            </button>
          </form>
        )}
      </div>

      <h3>{copy.addCredentialHeading}</h3>
      <form className="vault-form" onSubmit={handleAdd}>
        <div className="row">
          <select
            aria-label={copy.vaultProvider}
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
            aria-label={copy.credentialLabel}
            placeholder={copy.credentialLabelPlaceholder}
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            required
          />
          <input
            type="text"
            aria-label={copy.projectGroup}
            placeholder={copy.projectGroup}
            value={projectGroup}
            onChange={(e) => setProjectGroup(e.target.value)}
          />
        </div>
        <div className="row" style={{ marginTop: 8 }}>
          <input
            type="password"
            aria-label={copy.apiSecret}
            autoComplete="new-password"
            placeholder={copy.apiSecretPlaceholder}
            value={secretValue}
            onChange={(e) => setSecretValue(e.target.value)}
            required
            spellCheck={false}
            style={{ flex: 1 }}
          />
          <button type="submit" className="primary" disabled={!session.reauth_fresh}>
            {copy.saveCredential}
          </button>
          {secretValue && (
            <button type="button" onClick={() => setSecretValue("")}>
              {copy.clear}
            </button>
          )}
        </div>
        <p className="vayu-muted">{fillCopy(copy.providerInstruction, { provider })}</p>
        {label.trim() && creds.some((item) => item.label.toLowerCase() === label.trim().toLowerCase()) && (
          <p role="status">{fillCopy(copy.duplicateCredential, { label: label.trim() })}</p>
        )}
        {saveFailed && (
          <div className="row">
            <p role="status">{copy.credentialRetryHint}</p>
            <button
              type="button"
              onClick={() => {
                if (!secretValue) {
                  document.querySelector<HTMLInputElement>(`input[aria-label="${copy.apiSecret}"]`)?.focus();
                  return;
                }
                void handleAdd({ preventDefault() {} } as React.FormEvent);
              }}
            >
              {copy.retryCredentialSave}
            </button>
          </div>
        )}
      </form>

      <div className="row" style={{ marginTop: 16 }}>
        <h3 style={{ margin: 0 }}>{fillCopy(copy.storedCredentials, { count: total })}</h3>
        <span className="grow" />
        <input
          type="search"
          aria-label={copy.searchVault}
          placeholder={copy.searchLabelGroup}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          aria-label={copy.filterProvider}
          value={providerFilter}
          onChange={(e) => setProviderFilter(e.target.value)}
        >
          <option value="">{copy.allProviders}</option>
          <option value="openai">OpenAI</option>
          <option value="gemini">Gemini</option>
          <option value="anthropic">Anthropic</option>
          <option value="openrouter">OpenRouter</option>
          <option value="nvidia">NVIDIA NIM</option>
          <option value="custom">Custom</option>
        </select>
        <select
          aria-label={copy.filterStatus}
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="">{copy.allStatuses}</option>
          <option value="enabled">{copy.enabled}</option>
          <option value="disabled">{copy.disabled}</option>
          <option value="revoked">{copy.revoked}</option>
        </select>
        <button
          type="button"
          onClick={() => {
            setOffset(0);
            void refreshAll(0);
          }}
        >
          <RefreshCw aria-hidden="true" /> {copy.refresh}
        </button>
      </div>

      {creds.length === 0 ? (
        <p className="vayu-muted">{copy.noCredentials}</p>
      ) : (
        <div className="vault-list">
          {creds.map((c) => (
            <div key={c.credential_id} className="setting-row">
              <div>
                <strong>
                  {c.label} <span className="badge">{c.provider}</span>{" "}
                  <span className="badge">{credentialState(c, copy)}</span>
                </strong>
                <div className="vayu-muted">
                  {fillCopy(copy.hintGroup, {
                    hint: c.masked_hint,
                    group: c.project_group,
                    version: c.version,
                  })}
                  {c.reentry_required ? copy.reentryRequired : ""}
                </div>
              </div>
              <div className="row">
                <button
                  type="button"
                  onClick={async () => {
                    const run = async () => {
                      const res = await vayuApi.ownerTestCredential(c.credential_id);
                      onNotice(res.message);
                    };
                    try {
                      await run();
                      setActionRetry(null);
                    } catch (err) {
                      setActionRetry(() => run);
                      onNotice(err instanceof Error ? err.message : copy.couldNotUpdateCredential);
                    }
                  }}
                >
                  {copy.test}
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    setImpact(await vayuApi.ownerCredentialImpact(c.credential_id));
                  }}
                >
                  {copy.impact}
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
                  {copy.rotate}
                </button>
                <button
                  type="button"
                  disabled={!session.reauth_fresh || c.status === "revoked"}
                  onClick={async () => {
                    const next = c.status === "enabled" ? "disabled" : "enabled";
                    const run = async () => {
                      await vayuApi.ownerSetCredentialStatus(c.credential_id, next, c.version);
                      onNotice(fillCopy(copy.credentialStatus, { status: next }));
                      await refreshAll();
                    };
                    try {
                      await run();
                      setActionRetry(null);
                    } catch (err) {
                      setActionRetry(() => run);
                      onNotice(err instanceof Error ? err.message : copy.couldNotUpdateCredential);
                    }
                  }}
                >
                  {c.status === "enabled" ? copy.disable : copy.enable}
                </button>
                <button
                  type="button"
                  aria-label={fillCopy(copy.revokeNamed, { label: c.label })}
                  disabled={!session.reauth_fresh}
                  onClick={async () => {
                    if (!confirm(fillCopy(copy.revokeConfirm, { label: c.label }))) return;
                    const run = async () => {
                      await vayuApi.ownerDeleteCredential(c.credential_id);
                      onNotice(copy.revokedDeleted);
                      setImpact(null);
                      await refreshAll();
                    };
                    try {
                      await run();
                      setActionRetry(null);
                    } catch (err) {
                      setActionRetry(() => run);
                      onNotice(err instanceof Error ? err.message : copy.couldNotUpdateCredential);
                    }
                  }}
                >
                  <Trash2 aria-hidden="true" /> {copy.revoke}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {actionRetry && (
        <div className="row">
          <p role="status">{copy.credentialRetryHint}</p>
          <button
            type="button"
            onClick={() => {
              void actionRetry().then(() => setActionRetry(null)).catch((err) => {
                onNotice(err instanceof Error ? err.message : copy.couldNotUpdateCredential);
              });
            }}
          >
            {copy.retryCredentialAction}
          </button>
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
            {copy.previous}
          </button>
          <span className="vayu-muted">
            {fillCopy(copy.showingRange, {
              from: offset + 1,
              to: Math.min(offset + limit, total),
              total,
            })}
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
            {copy.next}
          </button>
        </div>
      )}

      {rotatingId && (
        <form className="review-box" onSubmit={handleRotateSubmit} style={{ marginTop: 12 }}>
          <strong>
            {fillCopy(copy.rotateHeading, { from: rotateVersion, to: rotateVersion + 1 })}
          </strong>
          <div className="row" style={{ marginTop: 8 }}>
            <input
              type="password"
              aria-label={copy.newRotatedSecret}
              autoComplete="new-password"
              placeholder={copy.newSecretValue}
              value={rotateSecret}
              onChange={(e) => setRotateSecret(e.target.value)}
              required
              style={{ flex: 1 }}
            />
            <button type="submit" className="primary">
              {copy.applyRotation}
            </button>
            <button
              type="button"
              onClick={() => {
                setRotateSecret("");
                setRotatingId(null);
              }}
            >
              {copy.cancel}
            </button>
          </div>
        </form>
      )}

      {impact && (
        <div className="review-box" style={{ marginTop: 12 }}>
          <div className="row">
            <ShieldAlert aria-hidden="true" />
            <strong>{fillCopy(copy.impactPreview, { provider: impact.provider })}</strong>
            <span className="grow" />
            <button type="button" onClick={() => setImpact(null)}>
              {copy.close}
            </button>
          </div>
          <p className="vayu-muted">{impact.warning}</p>
        </div>
      )}

      <button type="button" onClick={() => setAdvanced((open) => !open)}>
        {advanced ? copy.hideAdvancedInspection : copy.showAdvancedInspection}
      </button>

      {advanced && (
      <>
      <h3 style={{ marginTop: 20 }}>{copy.modelCatalog}</h3>
      <div className="vault-list">
        {catalog.map((m) => (
          <div key={m.model_id} className="setting-row">
            <div>
              <strong>{m.label}</strong>{" "}
              <span className="badge">{m.configured ? copy.configured : copy.notConfigured}</span>{" "}
              <span className="badge">{m.egress}</span>
              <div className="vayu-muted">
                {m.model_id} · {m.capabilities.join(", ")}
                {" · "}
                {m.available ? copy.modelAvailable : copy.modelUnavailable}
                {" · "}
                {m.validated_at
                  ? fillCopy(copy.lastValidated, { time: formatDisplayTime(m.validated_at, locale) })
                  : copy.lastValidatedMissing}
              </div>
            </div>
            <input
              type="checkbox"
              aria-label={fillCopy(copy.enableModel, { id: m.model_id })}
              checked={Boolean(m.enabled)}
              disabled={!session.reauth_fresh || m.model_id === "vayu-local-rules-v1"}
              onChange={async (e) => {
                try {
                  await vayuApi.ownerToggleModel(m.model_id, e.target.checked);
                  await refreshAll();
                } catch (err) {
                  onNotice(err instanceof Error ? err.message : copy.couldNotToggleModel);
                }
              }}
            />
          </div>
        ))}
      </div>

      {usage && (
        <>
          <h3 style={{ marginTop: 20 }}>{copy.spendOversight}</h3>
          <div className="setting-row">
            <div>
              <strong>
                ${usage.estimated_spend_usd.toFixed(4)} / ${usage.budget.monthly_limit_usd.toFixed(2)}{" "}
                <span className="badge">{copy.estimate}</span>
              </strong>
              <div className="vayu-muted">
                {fillCopy(copy.usageLine, {
                  tokens: usage.estimated_tokens,
                  pct: usage.utilization_pct,
                  stop: usage.budget.hard_stop ? copy.hardStopOn : copy.hardStopOff,
                })}
              </div>
            </div>
            <div className="row">
              <input
                type="number"
                aria-label={copy.monthlyBudget}
                value={monthlyLimit}
                min={0}
                step={1}
                onChange={(e) => setMonthlyLimit(e.target.value)}
                style={{ width: 90 }}
              />
              <input
                type="number"
                aria-label={copy.perTaskBudget}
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
                  onNotice(copy.budgetUpdated);
                  await refreshAll();
                }}
              >
                {copy.updateCaps}
              </button>
            </div>
          </div>
        </>
      )}

      {auditEvents.length > 0 && (
        <>
          <h3 style={{ marginTop: 20 }}>{copy.vaultAudit}</h3>
          <div className="vault-list">
            {auditEvents.map((ev) => (
              <div key={ev.audit_id} className="vayu-muted" style={{ fontSize: 12, padding: "4px 0" }}>
                <code>{ev.action}</code> — {ev.detail} ({formatDisplayTime(ev.timestamp, locale)})
              </div>
            ))}
          </div>
        </>
      )}
      </>
      )}
    </div>
  );
}
