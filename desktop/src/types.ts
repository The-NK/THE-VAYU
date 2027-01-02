export type AgentMode = "ask" | "plan" | "agent" | "research";

export interface AttachmentInspectResult {
  supported: boolean;
  filename: string;
  content_type?: string;
  size_bytes?: number;
  processing_destination?: string;
  reason?: string;
  message?: string;
}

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
  audit_entry_id?: string | null;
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
  layout?: WindowLayout | null;
  /** The answer to a question about the plan. It never changes the plan. */
  note?: string | null;
  undoable?: boolean;
  /** The PC was asked about a move with no reply and hasn't answered yet. */
  checking?: boolean;
  citations?: Array<string | { title?: string; url?: string; domain?: string }>;
}

export interface WindowChoice {
  window: string;
  app: string;
  label: string;
}

export interface WindowLayout {
  targets: Array<{
    name: string;
    side: "left" | "right";
    chosen?: WindowChoice | null;
    choices: WindowChoice[];
  }>;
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
  checked_at?: string;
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
  modes: Array<{ id: string; label: string; status: string; side_effects: string; reason?: string | null }>;
  tools: Array<{
    id: string;
    label: string;
    status: string;
    granted?: boolean;
    reason?: string;
  }>;
  speech_languages?: string[];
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

export interface SessionMe {
  principal_id: string;
  account_id: string;
  role: "owner" | "user";
  scopes: string[];
  device_id: string;
  reauth_fresh: boolean;
  reauth_expires_in: number;
}

export interface CredentialMetadata {
  credential_id: string;
  provider: string;
  label: string;
  project_group: string;
  quota_identity: string;
  status: "enabled" | "disabled" | "revoked";
  source: string;
  masked_hint: string;
  version: number;
  has_secret: boolean;
  reentry_required: boolean;
  overlap_until?: string | null;
  health?: "healthy" | "untested" | "expired" | "limited" | "invalid";
  models: string[];
  created_at: string;
  updated_at: string;
}

export interface CredentialPage {
  items: CredentialMetadata[];
  total: number;
  offset: number;
  limit: number;
  has_more: boolean;
}

export interface CredentialImpact {
  credential_id: string;
  provider: string;
  project_group: string;
  affected_models: string[];
  fallback_credentials_available: number;
  falls_back_to_local: boolean;
  warning: string;
}

export interface ModelSpec {
  model_id: string;
  label: string;
  capabilities: string[];
  cost_tier: string;
  egress: string;
  supports_vision: boolean;
  supports_tools: boolean;
  max_context_tokens: number;
  available: boolean;
  provider?: string;
  enabled?: boolean;
  configured?: boolean;
  validated_at?: string | null;
  est_cost_per_1k_tokens_usd?: number;
}

export interface UsageSummary {
  is_estimate: boolean;
  estimated_spend_usd: number;
  estimated_tokens: number;
  event_count: number;
  budget: {
    monthly_limit_usd: number;
    per_task_limit_usd: number;
    alert_threshold_pct: number;
    hard_stop: boolean;
  };
  utilization_pct: number;
  alert_triggered: boolean;
  error_counts: Record<string, number>;
}

export interface ResearchEvidence {
  title: string;
  url: string;
  domain: string;
  snippet: string;
  published_at: string;
  retrieved_at?: string;
  retrieval_status?: string;
  locator?: string;
  section?: string;
  source_id: string;
  trust_tier: string;
  quarantined: boolean;
  injection_flags: string[];
}

export interface ResearchResult {
  research_id: string;
  query: string;
  source_mode: string;
  status: string;
  filters: { domain: string; freshness_days: number | null };
  answer: {
    text: string;
    grounded: boolean;
    claim_verification: {
      verified_numbers: string[];
      unverified_numbers: string[];
    };
  };
  evidence: ResearchEvidence[];
  conflict_detected: boolean;
  injection_quarantined_count: number;
  uncertainty_note?: string | null;
  retrieved_at: string;
  cached: boolean;
  revision_id?: number;
  preset?: "quick" | "standard" | "deep";
  scope?: string;
  outline?: string[];
  coverage_gaps?: string[];
  stop_reason?: string;
  pinned_source_ids?: string[];
  excluded_source_ids?: string[];
}

export interface ResearchProviderInfo {
  id: string;
  label: string;
  scope: string;
  configured: boolean;
  general_web_search: boolean;
  notes: string;
}

export interface ResearchProviderCapabilities {
  general_web_search_enabled: boolean;
  active_scope: string;
  limitation_notice?: string | null;
  presets: Record<string, { max_results: number; max_calls: number }>;
  providers: ResearchProviderInfo[];
}

export interface FetchedUrlResult {
  source_id?: string;
  url: string;
  final_url?: string;
  domain?: string;
  retrieval_status: string;
  title?: string;
  main_text?: string;
  sections?: Array<{ locator: string; heading: string; text: string }>;
  sha256?: string;
  error?: string;
  retrieved_at: string;
}
