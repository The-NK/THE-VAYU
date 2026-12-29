import type {
  AuditEntry,
  MemoryExport,
  PermissionGrant,
  Routine,
  SecurityStatus,
  TaskSession,
} from "../types";

const BASE_URL =
  import.meta.env.VITE_VAYU_ENGINE_URL || "http://127.0.0.1:8420";

let bearer = "";
let conversation = crypto.randomUUID();
export class ApiError extends Error {
  constructor(
    public code: number,
    message: string,
  ) {
    super(message);
  }
}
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
    signal: init.signal ?? AbortSignal.timeout(10000),
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + credential,
      ...init.headers,
    },
  });
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    throw new ApiError(
      response.status,
      response.status === 401
        ? "Pair again with your engine key."
        : String(detail.detail || "Engine unavailable").replaceAll("_", " "),
    );
  }
  return response;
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
  const response = await send("/pair", { method: "POST" }, key);
  bearer = (await response.json()).token;
  conversation = crypto.randomUUID();
}
export async function stream(
  text: string,
  key: string,
  signal: AbortSignal,
  phase: (s: string) => void,
) {
  const start = performance.now();
  const response = await send("/commands/stream", {
    method: "POST",
    signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]),
    headers: { "Idempotency-Key": key },
    body: JSON.stringify({ text, device: "desktop", session_id: conversation }),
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
      if (item.error) throw new Error(item.error.replaceAll("_", " "));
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
      bearer = "";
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
  confirmTask: (taskId: string, approved: boolean) =>
    request<TaskSession>(`/tasks/${taskId}/confirm`, {
      method: "POST",
      body: JSON.stringify({ approved, device: "desktop" }),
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
};
