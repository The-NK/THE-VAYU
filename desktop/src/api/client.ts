import type {
  AgentMode,
  AuditEntry,
  CapabilityTable,
  CredentialImpact,
  CredentialMetadata,
  CredentialPage,
  DiagnosticsSnapshot,
  FetchedUrlResult,
  MemoryExport,
  ModelSpec,
  PairedDevice,
  PermissionGrant,
  ProviderCheckResult,
  ProviderStatus,
  ReminderItem,
  ResearchProviderCapabilities,
  ResearchResult,
  Routine,
  SecurityStatus,
  SessionMe,
  TaskSession,
  UsageSummary,
} from "../types";

const BASE_URL =
  import.meta.env.VITE_VAYU_ENGINE_URL || "http://127.0.0.1:8420";

let bearer = "";
let signedIn = new AbortController();
let conversation = crypto.randomUUID();
export class ApiError extends Error {
  constructor(
    public code: number,
    message: string,
  ) {
    super(message);
  }
}
/** Drops the token and every unfinished request, so a late answer can't reach the next sign-in. */
export function endSession() {
  bearer = "";
  signedIn.abort();
  signedIn = new AbortController();
}
const explain = (code: string) =>
  code === "sensitive_input"
    ? "That looks like a password, code or other secret, so Vayu didn’t use or save it."
    : code === "origin_denied"
      ? "This Vayu window is not an allowed engine origin."
      : code === "session_limit"
        ? "This engine already has the maximum number of signed-in sessions. Disconnect another session, then pair again."
        : code.replaceAll("_", " ");
async function send(path: string, init: RequestInit = {}, credential = bearer) {
  const url = new URL(BASE_URL);
  if (
    url.protocol !== "https:" &&
    !["localhost", "127.0.0.1"].includes(url.hostname)
  )
    throw new Error("HTTPS required for remote pairing.");
  const response = await fetch(BASE_URL + path, {
    ...init,
    redirect: "error",
    cache: "no-store",
    signal: AbortSignal.any([init.signal ?? AbortSignal.timeout(10000), signedIn.signal]),
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + credential,
      ...init.headers,
      "X-Vayu-Client-Version": "0.4.0",
    },
  });
  if (!response.ok) {
    if (response.status === 426)
      throw new ApiError(426, "Update Vayu to match this engine, then pair again.");
    const detail = await response.json().catch(() => ({}));
    throw new ApiError(
      response.status,
      response.status === 401
        ? "Pair again with your engine key."
        : explain(String(detail.detail || "Engine unavailable")),
    );
  }
  return response;
}
export interface PcJob {
  job_id: string;
  step_id: string;
  action: string;
  params: Record<string, unknown>;
  /** Time since a person last asked for or approved this work. */
  age_ms: number;
}

export interface PcReport {
  outcome: "done" | "failed" | "stopped" | "unverified";
  detail: string;
  seen?: unknown;
  code?: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  try {
    return await (await send(path, init)).json();
  } catch (err) {
    if (!init && err instanceof TypeError) return (await send(path)).json();
    throw err;
  }
}
export async function pair(key: string) {
  endSession();
  const response = await send("/pair", { method: "POST" }, key);
  bearer = (await response.json()).token;
  conversation = crypto.randomUUID();
}
/** Restores a session token already held by the native host. The pairing key stays unsaved. */
export function adoptSession(token: string) {
  endSession();
  bearer = token;
  conversation = crypto.randomUUID();
}
export function sessionToken() {
  return bearer;
}
export async function stream(
  text: string,
  key: string,
  signal: AbortSignal,
  phase: (s: string) => void,
  mode: AgentMode = "agent",
) {
  const start = performance.now();
  const response = await send("/commands/stream", {
    method: "POST",
    signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]),
    headers: { "Idempotency-Key": key },
    body: JSON.stringify({
      text,
      device: "desktop",
      session_id: conversation,
      mode,
    }),
  });
  const reader = response
    .body!.pipeThrough(new TextDecoderStream())
    .getReader();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) throw new Error("Stream interrupted. Check history.");
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop()!;
    for (const line of lines) {
      const item = JSON.parse(line);
      if (item.error) throw new Error(explain(item.error));
      if (item.phase) phase(item.phase);
      if (item.task)
        return {
          task: item.task as TaskSession,
          engine: item.engine as number,
          total: performance.now() - start,
        };
    }
  }
}
export const vayuApi = {
  logout: async () => {
    try {
      await request("/pairing", { method: "DELETE" });
    } finally {
      endSession();
    }
  },
  clear: () => request("/tasks", { method: "DELETE" }),
  preference: (key: string, value: string) =>
    request("/memory/preferences", {
      method: "POST",
      body: JSON.stringify({ key, value }),
    }),
  forget: (kind: string, key: string) =>
    request("/memory/" + kind + "/" + encodeURIComponent(key), {
      method: "DELETE",
    }),
  setMemoryEnabled: (enabled: boolean) =>
    request<{ memory_enabled: boolean }>("/memory/settings", {
      method: "PATCH",
      body: JSON.stringify({ enabled }),
    }),
  exportMemory: () => request<MemoryExport>("/memory/export"),
  confirmTask: (
    taskId: string,
    approved: boolean,
    binding?: {
      approval_id?: string | null;
      plan_version?: number;
      approval_digest?: string | null;
    },
  ) =>
    request<TaskSession>(`/tasks/${taskId}/confirm`, {
      method: "POST",
      body: JSON.stringify({
        approved,
        device: "desktop",
        ...(binding?.approval_id ? { approval_id: binding.approval_id } : {}),
        ...(binding?.plan_version ? { plan_version: binding.plan_version } : {}),
        ...(binding?.approval_digest
          ? { approval_digest: binding.approval_digest }
          : {}),
      }),
    }),
  editTaskPlan: (
    taskId: string,
    payload: {
      step_index?: number;
      recipient?: string;
      summary?: string;
      parameters?: { side: string } | { window: string };
    },
  ) =>
    request<TaskSession>(`/tasks/${taskId}/plan`, {
      method: "PATCH",
      body: JSON.stringify({ ...payload, device: "desktop" }),
    }),
  executePlan: (taskId: string) =>
    request<TaskSession>(`/tasks/${taskId}/execute`, {
      method: "POST",
      body: JSON.stringify({ device: "desktop" }),
    }),
  cancelTask: (taskId: string) =>
    request<TaskSession>(`/tasks/${taskId}/cancel`, { method: "POST" }),
  verifyTask: (taskId: string) =>
    request<TaskSession>(`/tasks/${taskId}/verify`, { method: "POST" }),
  undoTask: (taskId: string) =>
    request<TaskSession>(`/tasks/${taskId}/undo`, {
      method: "POST",
      body: JSON.stringify({ device: "desktop" }),
    }),
  desktopPoll: (enabled: boolean, pcId?: string) =>
    request<{
      job: PcJob | null;
      stop: boolean;
      permitted: boolean;
    }>("/desktop/poll", { method: "POST", body: JSON.stringify({ enabled, pc_id: pcId }) }),
  desktopResult: (jobId: string, result: PcReport) =>
    request<{ recorded: boolean }>(`/desktop/jobs/${jobId}/result`, {
      method: "POST",
      body: JSON.stringify(result),
    }),
  listTasks: () => request<TaskSession[]>("/tasks"),
  listAudit: () => request<AuditEntry[]>("/audit?limit=100"),
  reverseAudit: (entryId: string) =>
    request<AuditEntry>(`/audit/${entryId}/reverse`, { method: "POST" }),
  getSecurityStatus: () => request<SecurityStatus>("/security/status"),
  getMemory: () => request<MemoryExport>("/memory"),
  wipeMemory: () =>
    request<{ status: string }>("/memory", { method: "DELETE" }),
  listRoutines: () => request<Routine[]>("/routines"),
  toggleRoutine: (routineId: string, status: "active" | "paused") =>
    request<Routine>(`/routines/${routineId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  listPermissions: () => request<PermissionGrant[]>("/permissions"),
  updatePermission: (permissionId: string, granted: boolean) =>
    request<PermissionGrant>(`/permissions/${permissionId}`, {
      method: "PATCH",
      body: JSON.stringify({ granted }),
    }),
  getProviders: () => request<ProviderStatus>("/providers/status"),
  checkProvider: (provider?: string) =>
    request<ProviderCheckResult>("/providers/check", {
      method: "POST",
      body: JSON.stringify(provider ? { provider } : {}),
    }),
  listDevices: () => request<PairedDevice[]>("/devices"),
  createChallenge: (ttl_seconds = 120) =>
    request<{
      challenge_id: string;
      code: string;
      account_id: string;
      expires_at: string;
    }>("/pairing/challenge", {
      method: "POST",
      body: JSON.stringify({ ttl_seconds }),
    }),
  getPairingLink: () =>
    request<{ address: string | null; link: string | null }>("/pairing/link"),
  revokeDevice: (deviceId: string) =>
    request<{ revoked: boolean; device_id: string }>(`/devices/${deviceId}`, {
      method: "DELETE",
    }),
  listReminders: () => request<ReminderItem[]>("/reminders"),
  createReminder: (payload: {
    title: string;
    due_at: string;
    timezone: string;
    private?: boolean;
    idempotency_key?: string;
  }) =>
    request<ReminderItem>("/reminders", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateReminder: (id: string, patch: {status?: "cancelled" | "completed"; due_at?: string}) =>
    request<ReminderItem>(`/reminders/${id}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  deleteReminder: (id: string) =>
    request<{ deleted: boolean }>(`/reminders/${id}`, { method: "DELETE" }),
  transcribe: async (language: string, wav: Blob, signal: AbortSignal) => {
    const response = await send(`/voice/transcribe?language=${language}`, {
      method: "POST",
      body: wav,
      signal,
      headers: { "Content-Type": "audio/wav" },
    });
    return ((await response.json()) as { text: string }).text;
  },
  getCapabilities: () => request<CapabilityTable>("/capabilities"),
  getDiagnostics: () => request<DiagnosticsSnapshot>("/diagnostics"),
  getSessionMe: () => request<SessionMe>("/session/me"),
  ownerReauth: (pairing_key: string) =>
    request<{ reauth_fresh: boolean; reauth_expires_in: number }>("/owner/reauth", {
      method: "POST",
      body: JSON.stringify({ pairing_key }),
    }),
  listModels: () => request<ModelSpec[]>("/models"),
  ownerListCredentials: (params?: { q?: string; provider?: string; status?: string; offset?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.provider) qs.set("provider", params.provider);
    if (params?.status) qs.set("status", params.status);
    qs.set("offset", String(params?.offset ?? 0));
    qs.set("limit", String(params?.limit ?? 20));
    return request<CredentialPage>(`/owner/credentials?${qs.toString()}`);
  },
  ownerAddCredential: (payload: {
    provider: string;
    label: string;
    secret_value: string;
    project_group?: string;
    quota_identity?: string;
  }) =>
    request<CredentialMetadata>("/owner/credentials", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  ownerRotateCredential: (
    credentialId: string,
    payload: { new_secret_value: string; expected_version: number; overlap_seconds?: number },
  ) =>
    request<CredentialMetadata>(`/owner/credentials/${credentialId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  ownerSetCredentialStatus: (credentialId: string, status: "enabled" | "disabled" | "revoked", expected_version?: number) =>
    request<CredentialMetadata>(`/owner/credentials/${credentialId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, ...(expected_version ? { expected_version } : {}) }),
    }),
  ownerCredentialImpact: (credentialId: string) =>
    request<CredentialImpact>(`/owner/credentials/${credentialId}/impact`),
  ownerDeleteCredential: (credentialId: string) =>
    request<{ deleted: boolean; credential_id: string }>(`/owner/credentials/${credentialId}`, {
      method: "DELETE",
    }),
  ownerTestCredential: (credentialId: string) =>
    request<{ ok: boolean; status: string; message: string; latency_ms: number }>(
      `/owner/credentials/${credentialId}/test`,
      { method: "POST", body: JSON.stringify({}) },
    ),
  ownerGetCatalog: () => request<ModelSpec[]>("/owner/catalog"),
  ownerToggleModel: (modelId: string, enabled: boolean) =>
    request<ModelSpec>(`/owner/catalog/${encodeURIComponent(modelId)}`, {
      method: "PATCH",
      body: JSON.stringify({ enabled }),
    }),
  ownerGetUsage: () => request<UsageSummary>("/owner/usage"),
  ownerUpdateBudget: (payload: {
    monthly_limit_usd?: number;
    per_task_limit_usd?: number;
    alert_threshold_pct?: number;
    hard_stop?: boolean;
  }) =>
    request<UsageSummary>("/owner/budget", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  ownerGetAudit: () =>
    request<{
      vault_events: Array<{ audit_id: string; timestamp: string; action: string; detail: string; provider?: string | null }>;
      auth_failures: Array<{ event: string; principal_id: string; timestamp: string }>;
    }>("/owner/audit"),
  researchQuery: (payload: {
    query: string;
    domain_filter?: string;
    freshness_days?: number;
    limit?: number;
    preset?: "quick" | "standard" | "deep";
    test_fixture?: string;
    force_refresh?: boolean;
  }) =>
    request<ResearchResult>("/research/query", {
      method: "POST",
      signal: AbortSignal.timeout(60000),
      body: JSON.stringify(payload),
    }),
  researchProviders: () => request<ResearchProviderCapabilities>("/research/providers"),
  researchFetchUrl: (url: string) =>
    request<FetchedUrlResult>("/research/fetch-url", {
      method: "POST",
      signal: AbortSignal.timeout(30000),
      body: JSON.stringify({ url }),
    }),
  researchUpdateSources: (
    researchId: string,
    payload: { pin_ids?: string[]; exclude_ids?: string[] },
  ) =>
    request<ResearchResult>(`/research/${researchId}/sources`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getVersion: () =>
    request<{ api_version: string; compatible: boolean; features?: string[] }>("/version"),
  cancelResearch: (researchId: string) =>
    request<{ research_id: string; status: string }>(`/research/${researchId}/cancel`, {
      method: "POST",
    }),
};
