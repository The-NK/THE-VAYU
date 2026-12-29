import React, { useEffect, useRef, useState } from "react";
import { vayuApi } from "./api/client";
import type {
  AuditEntry,
  MemoryExport,
  PermissionGrant,
  Routine,
  SecurityStatus,
  TaskSession,
} from "./types";

type Tab = "command" | "live" | "audit" | "memory" | "security";

export function App() {
  const [tab, setTab] = useState<Tab>("command");
  const [input, setInput] = useState("");
  const [tasks, setTasks] = useState<TaskSession[]>([]);
  const [audit, setAudit] = useState<AuditEntry[]>([]);
  const [memory, setMemory] = useState<MemoryExport>({
    preferences: [],
    contacts: [],
    projects: [],
  });
  const [routines, setRoutines] = useState<Routine[]>([]);
  const [permissions, setPermissions] = useState<PermissionGrant[]>([]);
  const [security, setSecurity] = useState<SecurityStatus | null>(null);
  const [isListening, setIsListening] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  const commandInputRef = useRef<HTMLInputElement>(null);

  const refreshAll = async () => {
    try {
      const [t, a, s, m, r, p] = await Promise.all([
        vayuApi.listTasks(),
        vayuApi.listAudit(),
        vayuApi.getSecurityStatus(),
        vayuApi.getMemory(),
        vayuApi.listRoutines(),
        vayuApi.listPermissions(),
      ]);
      setTasks(t);
      setAudit(a);
      setSecurity(s);
      setMemory(m);
      setRoutines(r);
      setPermissions(p);
      setErrorBanner(null);
    } catch {
      setErrorBanner(
        "Engine disconnected. Start `uvicorn vayu_engine.api.app:app --port 8420` to run live commands."
      );
    }
  };

  useEffect(() => {
    void refreshAll();
  }, []);

  // Keyboard-first power user flow: Cmd/Ctrl + K focuses command input
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setTab("command");
        commandInputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const handleSubmit = async (e?: React.FormEvent, overrideText?: string) => {
    e?.preventDefault();
    const commandText = (overrideText ?? input).trim();
    if (!commandText) return;
    setInput("");
    try {
      await vayuApi.submitCommand(commandText);
      await refreshAll();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Command failed");
    }
  };

  const handleConfirm = async (taskId: string, approved: boolean) => {
    await vayuApi.confirmTask(taskId, approved);
    await refreshAll();
  };

  const handleVoiceToggle = () => {
    const SpeechRecognitionCtor =
      (window as unknown as { SpeechRecognition?: new () => unknown; webkitSpeechRecognition?: new () => unknown })
        .SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => unknown })
        .webkitSpeechRecognition;

    if (!SpeechRecognitionCtor) {
      setErrorBanner("Web Speech API unavailable in this WebView; type your command or use Cmd+K.");
      return;
    }

    const rec = new SpeechRecognitionCtor() as {
      lang: string;
      interimResults: boolean;
      onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
      onerror: () => void;
      onend: () => void;
      start: () => void;
    };
    rec.lang = "en-US";
    rec.interimResults = false;
    setIsListening(true);
    rec.onresult = (ev) => {
      const transcript = ev.results[0]?.[0]?.transcript || "";
      if (transcript) {
        void handleSubmit(undefined, transcript);
      }
    };
    rec.onerror = () => setIsListening(false);
    rec.onend = () => setIsListening(false);
    rec.start();
  };

  const activeTask = tasks[0] ?? null;

  return (
    <div className="vayu-shell">
      <aside className="vayu-rail">
        <div>
          <div className="vayu-brand">
            <h1>VAYU</h1>
            <p>The unseen force that moves the world.</p>
          </div>

          <nav className="vayu-nav" aria-label="Primary workspace navigation">
            <button
              className={tab === "command" ? "active" : ""}
              onClick={() => setTab("command")}
            >
              Command Center
            </button>
            <button
              className={tab === "live" ? "active" : ""}
              onClick={() => setTab("live")}
            >
              Live Agent View
            </button>
            <button
              className={tab === "audit" ? "active" : ""}
              onClick={() => setTab("audit")}
            >
              Audit Log ({audit.length})
            </button>
            <button
              className={tab === "memory" ? "active" : ""}
              onClick={() => setTab("memory")}
            >
              Memory & Routines
            </button>
            <button
              className={tab === "security" ? "active" : ""}
              onClick={() => setTab("security")}
            >
              Security & Permissions
            </button>
          </nav>
        </div>

        <div className="vayu-security-badge">
          <strong>{security?.sandbox_active ? "Sandbox Armed" : "Policy Standby"}</strong>
          <span className="vayu-muted">
            {security?.hard_blocks_enforced.length ?? 5} hard blocks ·{" "}
            {security?.blocked_attempts_logged ?? 0} blocked
          </span>
        </div>
      </aside>

      <main className="vayu-main">
        {errorBanner && (
          <div className="vayu-card confirm" style={{ marginBottom: 16 }}>
            <span className="vayu-pill warn">Notice</span>
            <p style={{ marginBottom: 0 }}>{errorBanner}</p>
          </div>
        )}

        {tab === "command" && (
          <>
            <form className="vayu-command-bar" onSubmit={handleSubmit}>
              <input
                ref={commandInputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Direct Vayu (Cmd+K)... e.g., Send message to John on Slack saying Ready"
                aria-label="Command Vayu"
              />
              <button
                type="button"
                className="vayu-btn"
                onClick={handleVoiceToggle}
              >
                {isListening ? "Listening..." : "Voice"}
              </button>
              <button type="submit" className="vayu-btn primary">
                Execute
              </button>
            </form>

            <div className="vayu-grid-2">
              <section className="vayu-card">
                <h2 style={{ marginTop: 0, fontSize: 16 }}>Task Stream & Continuity</h2>
                {tasks.length === 0 ? (
                  <p className="vayu-muted">
                    Tasks initiated on Android or Desktop appear here with full policy transparency.
                  </p>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    {tasks.map((task) => {
                      const cls =
                        task.status === "blocked"
                          ? "blocked"
                          : task.status === "awaiting_confirmation"
                            ? "confirm"
                            : task.status === "completed"
                              ? "completed"
                              : "";
                      return (
                        <div key={task.task_id} className={`vayu-card ${cls}`}>
                          <div style={{ display: "flex", justifyContent: "space-between" }}>
                            <span className="vayu-pill accent">
                              {task.origin_device} → {task.active_device}
                            </span>
                            <span
                              className={`vayu-pill ${
                                task.status === "blocked"
                                  ? "block"
                                  : task.status === "awaiting_confirmation"
                                    ? "warn"
                                    : "safe"
                              }`}
                            >
                              {task.status.replace("_", " ")}
                            </span>
                          </div>
                          <p style={{ fontWeight: 500, marginBottom: 6 }}>
                            {task.normalized_input}
                          </p>
                          <p className="vayu-muted" style={{ marginTop: 0 }}>
                            {task.summary}
                          </p>

                          {task.status === "awaiting_confirmation" && (
                            <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
                              <button
                                className="vayu-btn safe"
                                onClick={() => handleConfirm(task.task_id, true)}
                              >
                                Approve & Execute
                              </button>
                              <button
                                className="vayu-btn"
                                onClick={() => handleConfirm(task.task_id, false)}
                              >
                                Cancel
                              </button>
                            </div>
                          )}

                          {task.reversible_entry_ids.length > 0 && (
                            <button
                              className="vayu-btn"
                              style={{ marginTop: 8 }}
                              onClick={async () => {
                                await vayuApi.reverseAudit(task.reversible_entry_ids[0]);
                                await refreshAll();
                              }}
                            >
                              Reverse Action
                            </button>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>

              <section className="vayu-card">
                <h2 style={{ marginTop: 0, fontSize: 16 }}>Workspace Inspector</h2>
                {activeTask ? (
                  <>
                    <p className="vayu-muted">
                      Active Plan ({activeTask.steps.length} step
                      {activeTask.steps.length === 1 ? "" : "s"})
                    </p>
                    {activeTask.steps.map((s) => (
                      <div
                        key={s.step_id}
                        style={{
                          padding: 12,
                          borderRadius: 12,
                          border: "1px solid var(--border)",
                          marginBottom: 10,
                        }}
                      >
                        <span className="vayu-pill accent">{s.proposal.action_type}</span>
                        <p style={{ margin: "8px 0 4px" }}>{s.proposal.summary}</p>
                        <span className="vayu-muted">
                          Policy: {s.decision.verdict} · Risk: {s.decision.risk_level}
                        </span>
                      </div>
                    ))}
                  </>
                ) : (
                  <p className="vayu-muted">
                    Select or run a command to inspect structured action steps and sandbox bounds.
                  </p>
                )}
              </section>
            </div>
          </>
        )}

        {tab === "live" && (
          <section className="vayu-card">
            <h2 style={{ marginTop: 0 }}>Live Agent Activity & Sandbox View</h2>
            <p className="vayu-muted">
              Allowed research hosts: {security?.allowed_research_hosts.join(", ") || "None"}
            </p>
            {activeTask ? (
              <pre
                style={{
                  background: "#080b10",
                  padding: 16,
                  borderRadius: 12,
                  overflowX: "auto",
                  fontSize: 12,
                }}
              >
                {JSON.stringify(activeTask, null, 2)}
              </pre>
            ) : (
              <p className="vayu-muted">No task active.</p>
            )}
          </section>
        )}

        {tab === "audit" && (
          <section className="vayu-card">
            <h2 style={{ marginTop: 0 }}>Immutable Audit Log</h2>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {audit.map((entry) => (
                <div
                  key={entry.entry_id}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: 12,
                    border: "1px solid var(--border)",
                    borderRadius: 12,
                  }}
                >
                  <div>
                    <span className="vayu-pill">{entry.outcome}</span>{" "}
                    <strong style={{ marginLeft: 8 }}>{entry.summary}</strong>
                    <div className="vayu-muted" style={{ marginTop: 4 }}>
                      {entry.reason} · {entry.device}
                    </div>
                  </div>
                  {entry.reversible && (
                    <button
                      className="vayu-btn"
                      onClick={async () => {
                        await vayuApi.reverseAudit(entry.entry_id);
                        await refreshAll();
                      }}
                    >
                      Undo
                    </button>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {tab === "memory" && (
          <div className="vayu-grid-2">
            <section className="vayu-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <h2 style={{ margin: 0, fontSize: 16 }}>Encrypted Memory</h2>
                <button
                  className="vayu-btn danger"
                  onClick={async () => {
                    await vayuApi.wipeMemory();
                    await refreshAll();
                  }}
                >
                  Wipe Memory
                </button>
              </div>
              <p className="vayu-muted">
                Preferences: {memory.preferences.length} · Contacts: {memory.contacts.length} · Projects:{" "}
                {memory.projects.length}
              </p>
              {memory.contacts.map((c) => (
                <div key={c.contact_id} className="vayu-muted" style={{ marginBottom: 6 }}>
                  {c.name} ({c.preferred_channel})
                </div>
              ))}
            </section>

            <section className="vayu-card">
              <h2 style={{ marginTop: 0, fontSize: 16 }}>Routines</h2>
              {routines.length === 0 ? (
                <p className="vayu-muted">No routines configured yet.</p>
              ) : (
                routines.map((r) => (
                  <div
                    key={r.routine_id}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      padding: 10,
                      border: "1px solid var(--border)",
                      borderRadius: 12,
                      marginBottom: 8,
                    }}
                  >
                    <div>
                      <strong>{r.name}</strong>
                      <div className="vayu-muted">{r.trigger}</div>
                    </div>
                    <button
                      className="vayu-btn"
                      onClick={async () => {
                        await vayuApi.toggleRoutine(
                          r.routine_id,
                          r.status === "active" ? "paused" : "active"
                        );
                        await refreshAll();
                      }}
                    >
                      {r.status === "active" ? "Pause" : "Resume"}
                    </button>
                  </div>
                ))
              )}
            </section>
          </div>
        )}

        {tab === "security" && (
          <section className="vayu-card">
            <h2 style={{ marginTop: 0 }}>Security & Granular Permissions</h2>
            <p className="vayu-muted">
              Hard-blocked categories: {security?.hard_blocks_enforced.join(", ")}
            </p>
            <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 16 }}>
              {permissions.map((perm) => (
                <div
                  key={perm.permission_id}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: 12,
                    border: "1px solid var(--border)",
                    borderRadius: 12,
                  }}
                >
                  <div>
                    <strong>{perm.title}</strong>
                    <div className="vayu-muted">{perm.description}</div>
                  </div>
                  <button
                    className={`vayu-btn ${perm.granted ? "safe" : ""}`}
                    onClick={async () => {
                      await vayuApi.updatePermission(perm.permission_id, !perm.granted);
                      await refreshAll();
                    }}
                  >
                    {perm.granted ? "Granted" : "Revoked"}
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
