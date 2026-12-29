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

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!resp.ok) {
    const detail = await resp.text();
    throw new Error(detail || `HTTP ${resp.status}`);
  }
  return (await resp.json()) as T;
}

export const vayuApi = {
  submitCommand: (text: string, sessionId = "primary_session") =>
    request<TaskSession>("/commands", {
      method: "POST",
      body: JSON.stringify({ text, session_id: sessionId, device: "desktop" }),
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
  wipeMemory: () => request<{ status: string }>("/memory", { method: "DELETE" }),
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
