export type TaskStatus =
  | "planning"
  | "awaiting_confirmation"
  | "executing"
  | "completed"
  | "blocked"
  | "cancelled"
  | "failed";

export interface PlannedStep {
  step_id: string;
  proposal: {
    action_type: string;
    target_app?: string | null;
    summary: string;
    recipient?: string | null;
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
  routines: Routine[];
  preferences: Array<{ pref_id: string; key: string; value: string }>;
  contacts: Array<{
    contact_id: string;
    name: string;
    preferred_channel: string;
  }>;
  projects: Array<{
    project_id: string;
    name: string;
    status: string;
    summary: string;
  }>;
}
