import { useVoice } from "./voice";
import {
  AudioLines,
  Activity,
  History,
  Layers,
  ShieldCheck,
  Wind,
  Sun,
  Moon,
  Mic,
  ArrowUp,
  Search,
  LogOut,
  Volume2,
  Square,
  Trash2,
  RotateCcw,
  PenLine,
  CalendarDays,
  Bell,
  Globe,
  RefreshCw,
} from "lucide-react";
const tabs = [
  ["command", "Assistant", AudioLines],
  ["live", "Inspector", Activity],
  ["audit", "Activity", History],
  ["memory", "Memory", Layers],
  ["security", "Permissions", ShieldCheck],
] as const;
const ideas = [
  ["Take a note", "Write note ", PenLine],
  ["Plan an event", "Schedule Focus at 14:00", CalendarDays],
  ["Remind me", "Remind me in 10 minutes to stretch", Bell],
  ["Search the web", "Search for ", Globe],
] as const;
const landscape = (
  <svg
    className="wind"
    aria-hidden="true"
    viewBox="0 0 600 230"
    preserveAspectRatio="none"
  >
    {Array.from({ length: 54 }, (_, i) => (
      <path
        key={i}
        fill="none"
        stroke="currentColor"
        strokeWidth=".95"
        opacity={0.25 + i / 120}
        d={`M0 ${178 + i * 1.3} C 110 ${244 - i * 3}, 180 ${32 + i * 4}, 304 ${136 + i * 1.3} S 455 ${-70 + i * 5}, 625 ${60 + i * 2.8}`}
      />
    ))}
  </svg>
);
import { useEffect, useRef, useState } from "react";
import { vayuApi, pair, stream, ApiError } from "./api/client";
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
    routines: [],
  });
  const [routines, setRoutines] = useState<Routine[]>([]);
  const [permissions, setPermissions] = useState<PermissionGrant[]>([]);
  const [security, setSecurity] = useState<SecurityStatus | null>(null);
  const [paired, connect] = useState(false),
    [busy, setBusy] = useState(false),
    [offline, setOffline] = useState(!navigator.onLine);
  const [dark, theme] = useState(
    matchMedia("(prefers-color-scheme: dark)").matches,
  );
  const [message, notice] = useState(""),
    [phase, status] = useState(""),
    [query, search] = useState(""),
    [metric, measure] = useState("");
  const [pref, key] = useState(""),
    [value, edit] = useState("");
  const [link, preview] = useState(""),
    [alarms, remind] = useState<{ due: number; text: string }[]>([]);
  const [now, clock] = useState(Date.now());
  const voice = useVoice(setInput, notice);
  const field = useRef<HTMLInputElement>(null),
    work = useRef<AbortController | null>(null),
    running = useRef(false);
  const retry = useRef({ text: "", id: "" });
  const activeTask = tasks[0];
  const granted = (id: string) =>
    permissions.some((p) => p.permission_id === id && p.granted);
  useEffect(() => {
    if (!paired) return;
    const expiry = window.setTimeout(() => {
      cancel();
      reset();
      notice("Session expired. Pair again.");
    }, 3600000);
    return () => clearTimeout(expiry);
  }, [paired]);
  function reset() {
    connect(false);
    setTasks([]);
    setAudit([]);
    setSecurity(null);
    setMemory({ preferences: [], contacts: [], projects: [], routines: [] });
    setPermissions([]);
    setRoutines([]);
    setInput("");
    edit("");
    key("");
    search("");
    preview("");
    remind([]);
    voice.stop();
    setTab("command");
    retry.current = { text: "", id: "" };
  }
  async function run(fn: () => Promise<void>) {
    if (running.current) return;
    running.current = true;
    setBusy(true);
    notice("");
    try {
      await fn();
      setOffline(false);
    } catch (e) {
      if (e instanceof ApiError && e.code === 401) reset();
      if (e instanceof TypeError) setOffline(true);
      notice(
        e instanceof TypeError
          ? "Engine unreachable. Check the connection and refresh history."
          : e instanceof DOMException
            ? "Request interrupted. Check history before retrying."
            : e instanceof Error
              ? e.message
              : "Request failed",
      );
    } finally {
      running.current = false;
      setBusy(false);
      status("");
      work.current = null;
    }
  }
  async function load(page = tab) {
    if (page === "command" || page === "live")
      setTasks(await vayuApi.listTasks());
    if (page === "audit") setAudit(await vayuApi.listAudit());
    if (page === "security") setSecurity(await vayuApi.getSecurityStatus());
    if (page === "command" || page === "security")
      setPermissions(await vayuApi.listPermissions());
    if (page === "memory") {
      const data = await vayuApi.getMemory();
      setMemory(data);
      setRoutines(data.routines);
    }
  }
  function change(fn: () => Promise<unknown>) {
    void run(async () => {
      await fn();
      await load();
    });
  }
  function navigate(page: Tab) {
    if (running.current) return;
    voice.stop();
    preview("");
    setTab(page);
    void run(() => load(page));
  }
  function cancel() {
    work.current?.abort();
    voice.stop();
    preview("");
  }
  useEffect(() => {
    const shortcut = (e: KeyboardEvent) => {
      if (e.key === "Escape") cancel();
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && paired) {
        e.preventDefault();
        navigate("command");
        requestAnimationFrame(() => field.current?.focus());
      }
    };
    const lost = () => setOffline(true);
    const back = () => {
      setOffline(false);
      if (paired) void run(() => load(tab));
    };
    window.addEventListener("keydown", shortcut);
    window.addEventListener("offline", lost);
    window.addEventListener("online", back);
    return () => {
      window.removeEventListener("keydown", shortcut);
      window.removeEventListener("offline", lost);
      window.removeEventListener("online", back);
    };
  }, [paired, tab]);
  useEffect(() => {
    if (!alarms.length) return;
    const id = setInterval(() => clock(Date.now()), 1000);
    return () => clearInterval(id);
  }, [alarms]);
  function submit() {
    const text = input.trim();
    if (
      !text ||
      busy ||
      [
        "Checking microphone",
        "Loading local speech",
        "Listening",
        "Understanding",
      ].includes(voice.phase)
    )
      return;
    voice.stop();
    notice("");
    preview("");
    const reminder = text.match(
      /^remind me in (\d{1,4}) (seconds?|minutes?|hours?) to (.+)$/i,
    );
    if (reminder) {
      const duration =
        Number(reminder[1]) *
        ({ s: 1000, m: 60000, h: 3600000 }[reminder[2][0].toLowerCase()] || 0);
      if (!duration || duration > 86400000)
        return notice("Choose a time between one second and 24 hours.");
      remind([...alarms, { due: Date.now() + duration, text: reminder[3] }]);
      setInput("");
      return;
    }
    const term = text.match(/^search (?:for )?(.+)$/i);
    const app = text.match(/^open (maps|calendar|youtube)$/i);
    if (term || app) {
      if (
        /\b(password|otp|pin|secret|token|bank|wallet|crypto|payment|bitcoin|authenticator)\b/i.test(
          text,
        )
      )
        return notice("Sensitive searches are disabled.");
      if (!granted("browser.research"))
        return notice("Enable browser links in Permissions first.");
      preview(
        term
          ? "https://duckduckgo.com/?q=" + encodeURIComponent(term[1])
          : {
              maps: "https://maps.google.com/",
              calendar: "https://calendar.google.com/",
              youtube: "https://www.youtube.com/",
            }[app![1].toLowerCase()]!,
      );
      return;
    }
    void run(async () => {
      const controller = new AbortController();
      work.current = controller;
      if (retry.current.text !== text)
        retry.current = { text, id: crypto.randomUUID() };
      status("Understanding");
      const result = await stream(
        text,
        retry.current.id,
        controller.signal,
        status,
      );
      retry.current = { text: "", id: "" };
      setTasks((old) => [
        result.task,
        ...old.filter((t) => t.task_id !== result.task.task_id),
      ]);
      measure(
        result.engine +
          " ms engine · " +
          Math.max(0, result.total - result.engine).toFixed(0) +
          " ms transport & browser",
      );
      setInput("");
    });
  }
  const toggle = (
    <button aria-label="Switch theme" onClick={() => theme(!dark)}>
      {dark ? <Sun /> : <Moon />}
    </button>
  );
  const brand = (
    <strong className="brand">
      <Wind />
      VAYU
    </strong>
  );
  const alert = message && <p role="alert">{message}</p>;
  if (!paired)
    return (
      <main className="gate" data-dark={dark}>
        <section className="hero">
          {landscape}
          {brand}
          <h1>Pair your device</h1>
          <p>Enter the pairing key from your private Vayu engine.</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = e.currentTarget;
              const secret = String(new FormData(f).get("secret"));
              f.reset();
              void run(async () => {
                await pair(secret);
                connect(true);
                await load("command");
              });
            }}
          >
            <input
              aria-label="Pairing key"
              type="password"
              name="secret"
              required
              autoComplete="off"
              placeholder="Pairing key"
            />
            <button className="primary" disabled={busy}>
              {busy ? "Connecting…" : "Connect"}
            </button>
          </form>
          {alert}
          <small>
            One-hour session · Key never saved by Vayu in this browser
          </small>
        </section>
        {toggle}
      </main>
    );
  return (
    <div className="shell" data-dark={dark}>
      <aside>
        {brand}
        <nav>
          {tabs.map(([id, label, Icon]) => (
            <button
              key={id}
              disabled={busy}
              aria-current={tab === id ? "page" : undefined}
              onClick={() => navigate(id)}
            >
              <Icon />
              {label}
            </button>
          ))}
        </nav>
        <footer>
          <ShieldCheck /> Single-owner session
        </footer>
      </aside>
      <main>
        <header>
          <b>{tabs.find((t) => t[0] === tab)?.[1]}</b>
          <span className="grow" />
          <small>{offline ? "Offline" : busy ? "Working…" : "Paired"}</small>
          <button
            aria-label="Refresh"
            disabled={busy}
            onClick={() => navigate(tab)}
          >
            <RefreshCw />
          </button>
          {toggle}
          <button
            aria-label="Disconnect"
            disabled={busy}
            onClick={() => {
              if (confirm("Disconnect and dismiss tab reminders?"))
                void run(async () => {
                  try {
                    await vayuApi.logout();
                  } finally {
                    reset();
                  }
                });
            }}
          >
            <LogOut />
          </button>
        </header>
        {alert}
        {alarms.map((a, i) => (
          <article role="status" key={a.due}>
            <Bell />{" "}
            {now >= a.due ? "Due now" : new Date(a.due).toLocaleTimeString()} ·{" "}
            {a.text} · Only in this tab{" "}
            <button onClick={() => remind(alarms.filter((_, j) => i !== j))}>
              Dismiss
            </button>
          </article>
        ))}
        {tab === "command" && (
          <>
            <section className="hero">
              {landscape}
              <div className="label">
                <AudioLines /> VOICE ASSISTANT
              </div>
              <h1 aria-live="polite">
                {voice.phase || phase || "What’s on your mind?"}
              </h1>
              {voice.phase && (
                <div className="row">
                  <button onClick={voice.stop}>
                    <Square /> Stop
                  </button>
                  {voice.phase === "Speaking" && (
                    <button onClick={voice.pause}>Pause</button>
                  )}
                  {voice.phase === "Paused" && (
                    <button onClick={voice.resume}>Resume</button>
                  )}
                </div>
              )}
              {["Listening", "Understanding"].includes(voice.phase) && (
                <canvas
                  width="480"
                  height="70"
                  aria-label="Live microphone activity"
                  ref={voice.canvas}
                />
              )}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  submit();
                }}
              >
                <button
                  className="mic"
                  aria-label={
                    voice.phase === "Listening" ? "Finish dictation" : "Dictate"
                  }
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    if (voice.phase === "Listening") return voice.end.current();
                    if (!granted("voice.microphone"))
                      return notice(
                        "Enable Microphone & Voice in Permissions first.",
                      );
                    notice("");
                    preview("");
                    if (
                      input.trim() &&
                      !confirm("Replace the current draft with dictation?")
                    )
                      return;
                    setInput("");
                    void voice.listen();
                  }}
                >
                  <Mic />
                </button>
                <input
                  ref={field}
                  aria-label="Command"
                  placeholder="Type a command"
                  value={input}
                  disabled={busy}
                  maxLength={1500}
                  onChange={(e) => {
                    voice.stop();
                    setInput(e.target.value);
                    preview("");
                  }}
                />
                {work.current ? (
                  <button type="button" onClick={cancel}>
                    Cancel
                  </button>
                ) : (
                  <button
                    aria-label="Send"
                    className="primary"
                    disabled={
                      busy || !input.trim() || voice.phase === "Listening"
                    }
                  >
                    <ArrowUp />
                  </button>
                )}
              </form>
              <div className="row fine">
                <select
                  aria-label="Speech language"
                  disabled={!!voice.phase}
                  value={voice.lang}
                  onChange={(e) => voice.setLang(e.target.value)}
                >
                  <option value="quick">Quick commands · EN</option>
                  {[
                    "en-US",
                    "en-IN",
                    "hi-IN",
                    "ta-IN",
                    "es-ES",
                    "fr-FR",
                    "de-DE",
                  ].map((l) => (
                    <option key={l}>{l}</option>
                  ))}
                </select>
                <small>
                  {voice.lang === "quick"
                    ? "List events · Show my calendar · Open Maps, Calendar or YouTube"
                    : "Review before sending · English commands"}
                </small>
                <span className="grow" />
                <kbd>Ctrl / ⌘ K</kbd>
              </div>
            </section>
            {link && (
              <article>
                Share this address with an external site?{" "}
                <p>{decodeURIComponent(link)}</p>
                <a
                  href={link}
                  target="_blank"
                  rel="noreferrer"
                  onClick={() => preview("")}
                >
                  Open in new tab
                </a>
                <button onClick={cancel}>Cancel</button>
              </article>
            )}
            <div className="ideas">
              {ideas.map(([name, text, Icon]) => (
                <button
                  key={name}
                  disabled={busy}
                  onClick={() => {
                    voice.stop();
                    preview("");
                    setInput(text);
                    field.current?.focus();
                  }}
                >
                  <Icon />
                  {name}
                </button>
              ))}
            </div>
            <div className="row">
              <h2>Conversation</h2>
              <span className="grow" />
              <label>
                <Search />
                <input
                  aria-label="Search history"
                  placeholder="Search"
                  value={query}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
              <button
                disabled={busy}
                aria-label="Clear history"
                onClick={() =>
                  confirm(
                    "Clear all session conversations and pending plans? Files and audit records remain.",
                  ) && change(vayuApi.clear)
                }
              >
                <Trash2 />
              </button>
            </div>
            <small>{[voice.timing, metric].filter(Boolean).join(" · ")}</small>
            {!tasks.length && (
              <div className="empty">
                <AudioLines />
                <b>No commands yet</b>
                <p>
                  Choose a suggestion above. Manage tool access in Permissions.
                </p>
              </div>
            )}
            {tasks
              .filter((t) =>
                (t.normalized_input + t.summary)
                  .toLowerCase()
                  .includes(query.toLowerCase()),
              )
              .map((t) => (
                <article key={t.task_id}>
                  <div className="row">
                    <small>{new Date(t.created_at).toLocaleTimeString()}</small>
                    <span className="grow" />
                    <small>{t.status.replaceAll("_", " ")}</small>
                  </div>
                  <h3>{t.normalized_input}</h3>
                  <p>{t.summary}</p>
                  {t.status === "awaiting_confirmation" && (
                    <>
                      <ol>
                        {t.steps.map((s) => (
                          <li key={s.step_id}>{s.proposal.summary}</li>
                        ))}
                      </ol>
                      {t.steps.some(
                        (s) => s.proposal.action_type === "send_message",
                      ) ? (
                        <p>Preview only · Messaging unavailable</p>
                      ) : (
                        <button
                          disabled={busy}
                          className="primary"
                          onClick={() =>
                            change(() => vayuApi.confirmTask(t.task_id, true))
                          }
                        >
                          Approve plan
                        </button>
                      )}
                      <button
                        disabled={busy}
                        onClick={() =>
                          change(() => vayuApi.confirmTask(t.task_id, false))
                        }
                      >
                        Cancel
                      </button>
                    </>
                  )}
                  <div className="row">
                    <button
                      aria-label="Read aloud"
                      onClick={() => voice.speak(t.summary)}
                    >
                      <Volume2 />
                    </button>
                    <button
                      onClick={() => {
                        setInput(t.normalized_input);
                        preview("");
                        field.current?.focus();
                      }}
                    >
                      Edit
                    </button>
                    {t.reversible_entry_ids.map((id, i) => (
                      <button
                        key={id}
                        disabled={busy}
                        onClick={() =>
                          confirm("Undo this step?") &&
                          change(() => vayuApi.reverseAudit(id))
                        }
                      >
                        <RotateCcw /> Undo{" "}
                        {t.reversible_entry_ids.length > 1 ? i + 1 : ""}
                      </button>
                    ))}
                    {t === activeTask &&
                      t.status === "completed" &&
                      t.reversible_entry_ids.length > 0 &&
                      t.steps.at(-1)?.proposal.action_type ===
                        "create_note" && (
                        <button
                          onClick={() => {
                            setInput("Delete that note");
                            field.current?.focus();
                          }}
                        >
                          Delete that note
                        </button>
                      )}
                  </div>
                </article>
              ))}
          </>
        )}
        {tab === "live" && (
          <section className="vayu-card">
            <h2 style={{ marginTop: 0 }}>Latest plan</h2>
            <p className="vayu-muted">
              Allowed research hosts:{" "}
              {security?.allowed_research_hosts.join(", ") || "None"}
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
            <h2 style={{ marginTop: 0 }}>Activity log</h2>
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
                        if (confirm("Undo this step?"))
                          change(() => vayuApi.reverseAudit(entry.entry_id));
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
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <h2 style={{ margin: 0, fontSize: 16 }}>Encrypted Memory</h2>
                <button
                  className="vayu-btn danger"
                  onClick={async () => {
                    if (
                      confirm(
                        "Delete preferences, projects, contacts, patterns and routines?",
                      )
                    )
                      change(vayuApi.wipeMemory);
                  }}
                >
                  Wipe Memory
                </button>
              </div>
              <p className="vayu-muted">
                Preferences: {memory.preferences.length} · Contacts:{" "}
                {memory.contacts.length} · Projects: {memory.projects.length}
              </p>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  change(async () => {
                    await vayuApi.preference(pref, value);
                    key("");
                    edit("");
                  });
                }}
              >
                <input
                  required
                  aria-label="Preference name"
                  placeholder="Name"
                  value={pref}
                  onChange={(e) => key(e.target.value)}
                />
                <input
                  required
                  aria-label="Preference value"
                  placeholder="Value"
                  value={value}
                  onChange={(e) => edit(e.target.value)}
                />
                <button className="primary">Save</button>
              </form>
              {memory.preferences.map((p) => (
                <p key={p.key}>
                  {p.key} · {p.value}
                  <button
                    onClick={() => {
                      key(p.key);
                      edit(p.value);
                    }}
                  >
                    Edit
                  </button>
                  <button
                    onClick={() =>
                      confirm("Delete preference?") &&
                      change(() => vayuApi.forget("preferences", p.key))
                    }
                  >
                    Delete
                  </button>
                </p>
              ))}
              {memory.projects.map((p) => (
                <p key={p.project_id}>
                  {p.name} · {p.summary}
                  <button
                    onClick={() =>
                      confirm("Delete project?") &&
                      change(() => vayuApi.forget("projects", p.name))
                    }
                  >
                    Delete
                  </button>
                </p>
              ))}
              {memory.contacts.map((c) => (
                <div
                  key={c.contact_id}
                  className="vayu-muted"
                  style={{ marginBottom: 6 }}
                >
                  {c.name} ({c.preferred_channel})
                  <button
                    onClick={() =>
                      confirm("Delete contact?") &&
                      change(() => vayuApi.forget("contacts", c.name))
                    }
                  >
                    Delete
                  </button>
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
                        change(() =>
                          vayuApi.toggleRoutine(
                            r.routine_id,
                            r.status === "active" ? "paused" : "active",
                          ),
                        );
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
              Hard-blocked categories:{" "}
              {security?.hard_blocks_enforced.join(", ")}
            </p>
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: 10,
                marginTop: 16,
              }}
            >
              {permissions
                .filter(
                  (p) =>
                    !["apps.messaging", "android.accessibility"].includes(
                      p.permission_id,
                    ),
                )
                .map((perm) => (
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
                      <strong>
                        {perm.permission_id === "browser.research"
                          ? "Browser links"
                          : perm.title}
                      </strong>
                      <div className="vayu-muted">
                        {perm.permission_id === "browser.research"
                          ? "Review search, Maps, Calendar or YouTube links before opening."
                          : perm.permission_id === "calendar.events"
                            ? "Temporary Vayu calendar only. Events disappear on restart."
                            : perm.description}
                      </div>
                    </div>
                    <button
                      className={`vayu-btn ${perm.granted ? "safe" : ""}`}
                      onClick={async () => {
                        change(() =>
                          vayuApi.updatePermission(
                            perm.permission_id,
                            !perm.granted,
                          ),
                        );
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
