export type AgentMode = "ask" | "plan" | "agent";

export type TaskStatus =
  | "planning"
  | "planned"
  | "awaiting_confirmation"
  | "executing"
  | "completed"
  | "blocked"
  | "cancelled"
  | "failed"
  | "uncertain";

export interface PlannedStep {
  step_id: string;
  proposal: {
    action_type: string;
    target_app?: string | null;
    target_path?: string | null;
    summary: string;
    recipient?: string | null;
    parameters?: Record<string, unknown>;
  };
  decision: {
    verdict: "allow" | "require_confirmation" | "hard_block";
    risk_level: string;
    reason: string;
    rule_id: string;
  };
  status: string;
  result_summary?: string | null;
}

export interface TaskSession {
  task_id: string;
  session_id: string;
  account_id?: string;
  mode?: AgentMode;
  plan_version?: number;
  approval_id?: string | null;
  approval_digest?: string | null;
  approval_expires_at?: string | null;
  correlation_id?: string;
  elapsed_ms?: number | null;
  origin_device: string;
  active_device: string;
  raw_input: string;
  normalized_input: string;
  status: TaskStatus;
  summary: string;
  steps: PlannedStep[];
  confirmation_prompt?: string | null;
  block_category: string;
  reversible_entry_ids: string[];
  created_at: string;
  updated_at?: string;
}

export interface AuditEntry {
  entry_id: string;
  timestamp: string;
  device: string;
  action_type: string;
  summary: string;
  verdict: string;
  risk_level: string;
  outcome: string;
  reason: string;
  reversible: boolean;
}

export interface Routine {
  routine_id: string;
  name: string;
  trigger: string;
  command_template: string;
  status: "active" | "paused";
}

export interface PermissionGrant {
  permission_id: string;
  title: string;
  description: string;
  scope: string;
  granted: boolean;
}

export interface SecurityStatus {
  sandbox_active: boolean;
  hard_blocks_enforced: string[];
  memory_encrypted_at_rest: boolean;
  granted_permissions: number;
  total_permissions: number;
  blocked_attempts_logged: number;
  allowed_research_hosts: string[];
}

export interface MemoryExport {
  schema_version?: number;
  exported_at?: string;
  memory_enabled?: boolean;
  routines: Routine[];
  preferences: Array<{ pref_id: string; key: string; value: string }>;
  contacts: Array<{
    contact_id: string;
    name: string;
    preferred_channel: string;
    handle?: string;
  }>;
  projects: Array<{
    project_id: string;
    name: string;
    status: string;
    summary: string;
  }>;
}

export interface ProviderStatus {
  active_provider: string;
  active_model: string;
  credentials_configured: boolean;
  in_cooldown: boolean;
  cooldown_remaining_seconds: number;
  latency: {
    samples: number;
    p50_ms: number | null;
    p95_ms: number | null;
    calls: number;
  };
  error_counts: Record<string, number>;
  providers: Array<{
    id: string;
    label: string;
    model: string;
    status: string;
    egress: string;
    configured: boolean;
  }>;
}

export interface ProviderCheckResult {
  provider: string;
  model: string;
  ok: boolean;
  status: string;
  error_kind: string;
  message: string;
  latency_ms: number;
  retry_after_seconds?: number | null;
  attempts: number;
}

export interface PairedDevice {
  device_id: string;
  device_name: string;
  platform: string;
  account_id: string;
  paired_at: string;
  last_seen: string;
  revoked: boolean;
}

export interface ReminderItem {
  reminder_id: string;
  title: string;
  due_at_input: string;
  due_at_utc: string;
  timezone: string;
  private: boolean;
  status: string;
  delivery: string;
}

export interface CapabilityTable {
  modes: Array<{ id: string; label: string; status: string; side_effects: string }>;
  tools: Array<{
    id: string;
    label: string;
    status: string;
    granted?: boolean;
    reason?: string;
  }>;
  hard_blocks: string[];
}

export interface DiagnosticsSnapshot {
  version: string;
  environment: string;
  request_id: string;
  checkpoint_ok: boolean;
  memory_enabled: boolean;
  task_count: number;
  reminder_count: number;
  calendar_event_count: number;
  paired_device_count: number;
  secrets_exposed: boolean;
  provider: ProviderStatus;
}
