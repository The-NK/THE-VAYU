import { useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowUp,
  AudioLines,
  Command,
  Bell,
  CalendarDays,
  Globe,
  History,
  Layers,
  LogOut,
  Mic,
  Moon,
  PenLine,
  RefreshCw,
  Search,
  Settings as SettingsIcon,
  ShieldCheck,
  Sparkles,
  Square,
  Sun,
  Trash2,
} from "lucide-react";
import { ApiError, adoptSession, conversationId, endSession, pair, selectConversation, sessionToken, startConversation, stream, vayuApi } from "./api/client";
import { ApprovalDialog } from "./components/ApprovalDialog";
import { CommandPalette, type PaletteAction } from "./components/CommandPalette";
import { FloatingOrb, type OrbState } from "./components/FloatingOrb";
import { PcControlCard } from "./components/PcControlCard";
import { OnboardingCard } from "./components/OnboardingCard";
import { ResearchPanel, clearResearchFilters } from "./components/ResearchPanel";
import { spokenTaskText } from "./components/TaskCard";
import { preserveTranslation } from "./translation";
import { SettingsCenter } from "./components/SettingsCenter";
import { TaskCard } from "./components/TaskCard";
import { VayuMark } from "./components/VayuMark";
import { LOCALES, fillCopy, formatDisplayDateTime, formatDisplayNumber, formatDisplayTime, navLabel, phaseLabel } from "./i18n";
import { native, pc, useNativeOrb, usePcControl } from "./native";
import { acknowledged, answered, focusOf, listed, NO_WORK, sendsOnEnter, type Work } from "./session";
import { adoptAccount, loadSettings, releaseAccount, saveSettings, type AgentMode, type VayuSettings } from "./settings";
import type {
  AuditEntry,
  MemoryExport,
  CapabilityTable,
  PairedDevice,
  PermissionGrant,
  ReminderItem,
  Routine,
  SecurityStatus,
  SessionMe,
} from "./types";
import { SPEECH_LANGUAGES, recognitionLang, useVoice } from "./voice";

const tabs = [
  ["command", "Assistant", AudioLines],
  ["live", "Inspector", Activity],
  ["audit", "Activity", History],
  ["memory", "Memory", Layers],
  ["security", "Permissions", ShieldCheck],
  ["settings", "Settings", SettingsIcon],
] as const;

const ideas = [
  ["ideaNote", "Write note ", PenLine],
  ["ideaEvent", "Schedule Focus at 14:00", CalendarDays],
  ["ideaRemind", "Remind me in 10 minutes to stretch", Bell],
  ["ideaSearch", "Search for ", Globe],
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

type Tab = "command" | "live" | "audit" | "memory" | "security" | "settings";

function safeAuditText(value: string) {
  return value.replace(/\b(password|secret|token|credential|api[_-]?key)\s*[:=]\s*\S+/gi, "$1=[hidden]");
}

function reminderTime(item: ReminderItem, locale: Parameters<typeof formatDisplayDateTime>[1]) {
  try {
    return formatDisplayDateTime(item.due_at_utc, locale, item.timezone) + " (" + item.timezone + ")";
  } catch {
    // Older engines accepted invalid zone names on offset-qualified timestamps.
    return new Date(item.due_at_utc).toUTCString() + " (saved timezone unavailable)";
  }
}

function mixedScript(text: string) {
  let latin = false;
  let other = false;
  for (const char of text) {
    const code = char.codePointAt(0) ?? 0;
    if ((code >= 65 && code <= 90) || (code >= 97 && code <= 122)) latin = true;
    else if (code > 127) other = true;
  }
  return latin && other;
}

export function App() {
  const [settings, setSettings] = useState<VayuSettings>(() => loadSettings());
  const [systemDark, setSystemDark] = useState(
    () => window.matchMedia("(prefers-color-scheme: dark)").matches,
  );
  const [systemReducedMotion, setSystemReducedMotion] = useState(
    () => Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches),
  );
  const [batterySaving, setBatterySaving] = useState(false);
  const [tab, setTab] = useState<Tab>("command");
  const [mode, setMode] = useState<AgentMode>(() => settings.defaultMode);
  const [heldMode, setHeldMode] = useState<AgentMode | null>(null);
  const [engineModes, setEngineModes] = useState<
    { id: string; label: string; status: string; reason?: string | null }[]
  >([]);
  const [activeModel, setActiveModel] = useState<string | null>(null);
  const [modelKnown, setModelKnown] = useState(false);
  const [onboardingProviders, setOnboardingProviders] = useState<
    Array<{ id: string; label: string; model: string; configured: boolean }> | null
  >(null);
  const [pairedDevices, setPairedDevices] = useState<PairedDevice[] | null>(null);
  const [engineTools, setEngineTools] = useState<CapabilityTable["tools"] | null>(null);
  const [capabilityFailed, setCapabilityFailed] = useState(false);
  const [input, setInput] = useState("");
  const [history, setHistory] = useState(NO_WORK);
  const { tasks } = history;
  const [audit, setAudit] = useState<AuditEntry[]>([]);
  const [memory, setMemory] = useState<MemoryExport>({
    preferences: [],
    contacts: [],
    projects: [],
    routines: [],
    memory_enabled: true,
  });
  const [routines, setRoutines] = useState<Routine[]>([]);
  const [permissions, setPermissions] = useState<PermissionGrant[]>([]);
  const [security, setSecurity] = useState<SecurityStatus | null>(null);
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [historyReady, setHistoryReady] = useState(false);
  const [reminderReady, setReminderReady] = useState(false);
  const [paired, connect] = useState(false);
  const [topics, setTopics] = useState<string[]>([]);
  const [topic, setTopic] = useState("");
  const [restoring, setRestoring] = useState(native);
  const [busy, setBusy] = useState(false);
  const [offline, setOffline] = useState(!navigator.onLine);
  const [message, notice] = useState("");
  const [staleApprovals, setStaleApprovals] = useState<Record<string, string>>({});
  const [phase, status] = useState("");
  const [query, search] = useState("");
  const [metric, measure] = useState("");
  const [sessionLatency, setSessionLatency] = useState<{
    ui: number[];
    phase: number[];
    speech: number[];
    tts: number[];
    tool: number[];
    partial: number[];
    final: number[];
    windowMs: number | null;
  }>({ ui: [], phase: [], speech: [], tts: [], tool: [], partial: [], final: [], windowMs: null });
  const speechTimingSeen = useRef("");
  const partialSeen = useRef<number | null>(null);
  const finalSeen = useRef<number | null>(null);
  const ttsStarted = useRef(0);
  const [pref, key] = useState("");
  const [value, edit] = useState("");
  const [link, preview] = useState("");
  const [alarms, remind] = useState<{ due: number; text: string }[]>([]);
  const pendingReminder = useRef<{text: string; due: number; key: string} | null>(null);
  const pairKey = useRef<HTMLInputElement>(null);
  const [pairError, setPairError] = useState("");
  const [now, clock] = useState(Date.now());
  const [showOnboarding, setShowOnboarding] = useState(() => !settings.onboardingCompleted);
  const [session, setSession] = useState<SessionMe | null>(null);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [approvalOpen, setApprovalOpen] = useState(false);
  const approvalTaskId = useRef("");
  const [pcUnavailable, setPcUnavailable] = useState("");
  const [hidePrivate, setHidePrivate] = useState(false);
  const [permissionReview, setPermissionReview] = useState("");
  const [taskFilter, setTaskFilter] = useState<"all" | "active" | "completed">("all");
  const [dateFilter, setDateFilter] = useState<"all" | "today">("all");
  const [deviceFilter, setDeviceFilter] = useState("all");
  const [actionDevice, setActionDevice] = useState("desktop");
  const actionDeviceRef = useRef("desktop");
  const [approvedParams, setApprovedParams] = useState<Record<string, string>>({});
  const [taskUpdate, setTaskUpdate] = useState("");
  const [taskUpdateCount, setTaskUpdateCount] = useState(0);
  const [taskUpdateId, setTaskUpdateId] = useState("");
  const [revealTask, setRevealTask] = useState("");
  const lastTaskNotice = useRef("");
  const noticeScroll = useRef<number | null>(null);
  const textModelConsented = useRef(false);
  const [showArchived, setShowArchived] = useState(false);
  const [feedback, setFeedback] = useState<Record<string, string>>({});

  async function refreshSession() {
    const mine = signIn.current;
    try {
      const me = await vayuApi.getSessionMe();
      if (mine !== signIn.current) return;
      setSession(me);
      const scoped = adoptAccount(me.account_id);
      setSettings(scoped);
      setShowOnboarding(!scoped.onboardingCompleted);
    } catch {
      if (mine !== signIn.current) return;
      setSession(null);
    }
  }

  const dark =
    settings.theme === "dark" ? true : settings.theme === "light" ? false : systemDark;
  const copy = LOCALES[settings.displayLocale] || LOCALES.en;

  const [engineLanguages, setEngineLanguages] = useState<string[]>([]);
  const engineSpeech = useRef({ known: false, languages: [] as string[] });
  async function refreshEngineLanguages() {
    if (!paired) {
      engineSpeech.current = { known: false, languages: [] };
      setEngineLanguages([]);
      setActiveModel(null);
      setModelKnown(false);
      setPairedDevices(null);
      setEngineTools(null);
      setCapabilityFailed(false);
      return;
    }
    const mine = signIn.current;
    try {
      const table = await vayuApi.getCapabilities();
      if (mine !== signIn.current) return;
      const languages = table.speech_languages ?? [];
      engineSpeech.current = { known: true, languages };
      setEngineLanguages(languages);
      setEngineModes(table.modes ?? []);
      setEngineTools(table.tools ?? []);
      setCapabilityFailed(false);
    } catch {
      if (mine !== signIn.current) return;
      setCapabilityFailed(true);
      // Keep the last known snapshot if this refresh fails.
    }
    try {
      const providers = await vayuApi.getProviders();
      if (mine !== signIn.current) return;
      const model = typeof providers.active_model === "string" ? providers.active_model.trim() : "";
      setActiveModel(model || null);
      setModelKnown(true);
      setOnboardingProviders(
        Array.isArray(providers.providers)
          ? providers.providers.map((provider) => ({
              id: provider.id,
              label: provider.label,
              model: provider.model,
              configured: provider.configured === true,
            }))
          : null,
      );
    } catch {
      if (mine !== signIn.current) return;
      setActiveModel(null);
      setModelKnown(true);
      setOnboardingProviders(null);
    }
    try {
      const devices = await vayuApi.listDevices();
      if (mine !== signIn.current) return;
      const listed = (Array.isArray(devices) ? devices : []).filter(
        (device) => !device.account_id || !session?.account_id || device.account_id === session.account_id,
      );
      setPairedDevices(listed);
      const chosen = actionDeviceRef.current;
      if (chosen !== "desktop" && !listed.some((device) => device.device_id === chosen && !device.revoked)) {
        const revoked = listed.find((device) => device.device_id === chosen);
        notice(fillCopy(copy.deviceRevokedNotice, { device: revoked?.device_name || chosen }));
        actionDeviceRef.current = "desktop";
        setActionDevice("desktop");
      }
    } catch {
      if (mine !== signIn.current) return;
      setPairedDevices(null);
    }
  }
  useEffect(() => {
    void refreshEngineLanguages();
  }, [paired]);

  useEffect(() => {
    setSessionLatency((old) => old.windowMs == null ? { ...old, windowMs: Math.round(performance.now()) } : old);
  }, []);

  const recognized = useRef("");
  const editingCorrection = useRef(false);
  const [reviewingCorrection, setReviewingCorrection] = useState(false);
  const [keptDraft, setKeptDraft] = useState(false);
  const [recognitionFinal, setRecognitionFinal] = useState(true);
  const [recognitionConfidence, setRecognitionConfidence] = useState<number | null>(null);
  const acceptRecognized = (text: string, final = true, confidence?: number) => {
    if (editingCorrection.current) return;
    const normalized = text.replace(/\s+/g, " ").trim();
    recognized.current = normalized;
    setReviewingCorrection(true);
    setRecognitionFinal(final);
    setRecognitionConfidence(
      typeof confidence === "number" && confidence >= 0 && confidence <= 1 ? confidence : null,
    );
    setInput(normalized);
  };
  const voice = useVoice(acceptRecognized, notice, {
    engineLanguages,
    readEngineLanguages: () =>
      engineSpeech.current.known ? engineSpeech.current.languages : null,
    inputDeviceId: settings.inputDeviceId,
    rate: settings.voiceRate,
    voiceUri: settings.voiceUri,
    muted: settings.micMuted,
    noiseSuppression: settings.noiseSuppression,
  });

  useEffect(() => {
    const match = voice.timing.match(/^(\d+)/);
    if (!match || speechTimingSeen.current === voice.timing) return;
    speechTimingSeen.current = voice.timing;
    const sample = Number(match[1]);
    setSessionLatency((old) => ({ ...old, speech: [...old.speech, sample].slice(-40) }));
  }, [voice.timing]);

  useEffect(() => {
    if (voice.phase !== "Speaking" || !ttsStarted.current) return;
    const sample = Math.max(0, Math.round(performance.now() - ttsStarted.current));
    ttsStarted.current = 0;
    setSessionLatency((old) => ({ ...old, tts: [...old.tts, sample].slice(-40) }));
  }, [voice.phase]);

  useEffect(() => {
    if (voice.partialMs == null) {
      partialSeen.current = null;
      return;
    }
    if (partialSeen.current === voice.partialMs) return;
    partialSeen.current = voice.partialMs;
    setSessionLatency((old) => ({ ...old, partial: [...old.partial, voice.partialMs as number].slice(-40) }));
  }, [voice.partialMs]);

  useEffect(() => {
    if (voice.finalMs == null) {
      finalSeen.current = null;
      return;
    }
    if (finalSeen.current === voice.finalMs) return;
    finalSeen.current = voice.finalMs;
    setSessionLatency((old) => ({ ...old, final: [...old.final, voice.finalMs as number].slice(-40) }));
  }, [voice.finalMs]);

  const field = useRef<HTMLTextAreaElement>(null);
  const attachField = useRef<HTMLInputElement>(null);
  const [attachmentNote, setAttachmentNote] = useState("");
  const [attachmentName, setAttachmentName] = useState("");
  const work = useRef<AbortController | null>(null);
  const running = useRef(false);
  const signIn = useRef(0);
  const retry = useRef({ text: "", id: "" });
  const translationSource = useRef("");
  const [translateOpen, setTranslateOpen] = useState(false);
  const [translateTarget, setTranslateTarget] = useState("Hindi");
  const focus = focusOf(history, Date.now());
  const pendingApproval = history.tasks.find(
    (task) =>
      task.status === "awaiting_confirmation" &&
      Boolean(task.approval_id && task.approval_digest) &&
      !(Date.parse(task.approval_expires_at ?? "") <= Date.now()) &&
      !task.steps.some((step) => Array.isArray(step.proposal?.parameters?.ambiguous_contacts) && step.proposal.parameters.ambiguous_contacts.length > 0),
  );
  const reviewTaskId = pendingApproval?.task_id ?? "";
  useEffect(() => {
    if (!reviewTaskId) {
      approvalTaskId.current = "";
      setApprovalOpen(false);
      return;
    }
    if (approvalTaskId.current !== reviewTaskId) {
      approvalTaskId.current = reviewTaskId;
      setApprovalOpen(true);
    }
  }, [reviewTaskId]);
  const showTasks = async () => {
    const mine = signIn.current;
    try {
      const list = await vayuApi.listTasks();
      if (mine !== signIn.current) return;
      setHistory((old) => listed(old, list));
      setHistoryReady(true);
    } catch (e) {
      if (mine !== signIn.current) return;
      setHistoryReady(true);
      throw e;
    }
  };
  const lostSession = (e: unknown) => {
    if (!(e instanceof ApiError) || ![401, 426].includes(e.code)) return;
    reset();
    notice(e.message);
  };
  const refreshTasks = () => void showTasks().catch(lostSession);
  const pcControl = usePcControl(
    paired,
    refreshTasks,
    notice,
    lostSession,
    settings.displayLocale,
  );
  const presenting = !!pcControl.status?.presentation_mode;
  const maskPrivate = hidePrivate || presenting;

  // A step on the PC finishes later, and another device can answer a request, so watch until it settles.
  const unsettled =
    focus.kind === "running" || focus.kind === "review" || history.tasks.some((task) => task.checking);
  useEffect(() => {
    if (!paired || !unsettled) return;
    const id = setInterval(refreshTasks, 1500);
    return () => clearInterval(id);
  }, [paired, unsettled]);

  // An expired request can no longer be approved, so stop offering it.
  const expires = Date.parse(focus.task?.approval_expires_at ?? "");
  useEffect(() => {
    if (focus.kind !== "review" || !(expires > Date.now())) return;
    const id = setTimeout(() => clock(Date.now()), expires - Date.now() + 50);
    return () => clearTimeout(id);
  }, [focus.kind, expires]);

  const granted = (id: string) =>
    permissions.some((p) => p.permission_id === id && p.granted);

  useEffect(() => {
    const micGranted = permissions.some((item) => item.permission_id === "voice.microphone" && item.granted);
    if ((voice.phase === "Listening" || voice.micActive) && permissions.length > 0 && !micGranted) {
      voice.stop();
    }
  }, [permissions, voice]);

  useEffect(() => {
    if (!paired) return;
    const refreshPermissions = () => {
      void vayuApi.listPermissions().then((rows) => setPermissions(rows)).catch(() => {});
    };
    window.addEventListener("focus", refreshPermissions);
    return () => window.removeEventListener("focus", refreshPermissions);
  }, [paired]);

  function updateSettings(next: VayuSettings) {
    setSettings(next);
    saveSettings(next);
    setShowOnboarding(!next.onboardingCompleted);
  }

  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key !== "vayu.settings.v1" || !event.newValue) return;
      setSettings(loadSettings());
      notice(copy.settingsLastWrite);
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, [copy.settingsLastWrite]);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const listener = (e: MediaQueryListEvent) => setSystemDark(e.matches);
    mq.addEventListener?.("change", listener);
    return () => mq.removeEventListener?.("change", listener);
  }, []);

  useLayoutEffect(() => {
    if (noticeScroll.current == null) return;
    window.scrollTo(0, noticeScroll.current);
    noticeScroll.current = null;
  }, [taskUpdate, taskUpdateCount]);

  useEffect(() => {
    if (!revealTask || hidePrivate || presenting) return;
    const card = document.getElementById(`task-${revealTask}`);
    card?.scrollIntoView({ block: "nearest" });
    card?.focus();
  }, [revealTask, hidePrivate, presenting, tab]);

  useEffect(() => {
    const mq = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    if (!mq) return;
    const listener = (e: MediaQueryListEvent) => setSystemReducedMotion(e.matches);
    mq.addEventListener?.("change", listener);
    return () => mq.removeEventListener?.("change", listener);
  }, []);

  useEffect(() => {
    const host = navigator as Navigator & {
      getBattery?: () => Promise<{
        level: number;
        charging: boolean;
        addEventListener: (type: string, listener: () => void) => void;
        removeEventListener: (type: string, listener: () => void) => void;
      }>;
    };
    if (!host.getBattery) return;
    let live = true;
    let battery: Awaited<ReturnType<NonNullable<typeof host.getBattery>>> | undefined;
    const update = () => {
      if (live && battery) setBatterySaving(!battery.charging && battery.level <= 0.2);
    };
    void host.getBattery().then((next) => {
      battery = next;
      update();
      next.addEventListener("levelchange", update);
      next.addEventListener("chargingchange", update);
    }).catch(() => {});
    return () => {
      live = false;
      battery?.removeEventListener("levelchange", update);
      battery?.removeEventListener("chargingchange", update);
    };
  }, []);

  useEffect(() => {
    const stopWhenHidden = () => {
      if (document.hidden && (voice.phase === "Listening" || voice.micActive)) voice.stop();
    };
    document.addEventListener("visibilitychange", stopWhenHidden);
    return () => document.removeEventListener("visibilitychange", stopWhenHidden);
  }, [voice]);

  useEffect(() => {
    document.documentElement.dir = settings.rtl ? "rtl" : "ltr";
    document.documentElement.lang =
      settings.displayLocale === "ar-XA" ? "ar" : settings.displayLocale === "te" ? "te" : "en";
    document.documentElement.setAttribute("data-text-scale", String(settings.textScale));
    if (native) void pc.trayLocale(settings.displayLocale).catch(() => {});
  }, [settings.rtl, settings.displayLocale, settings.textScale]);

  useEffect(() => {
    if (!paired) return;
    const expiry = window.setTimeout(() => {
      cancel();
      void vayuApi.logout().finally(() => {
        reset();
        notice(copy.sessionExpiredNotice);
      });
    }, 3600000);
    return () => clearTimeout(expiry);
  }, [paired]);

  useEffect(() => {
    if (!paired) return;
    const id = window.setTimeout(() => {
      const active = document.activeElement;
      if (active && active !== document.body && active !== document.documentElement) return;
      const skip = document.querySelector<HTMLButtonElement>(`[aria-label='${copy.skipOnboarding}']`);
      if (skip) skip.focus();
      else field.current?.focus();
    }, 60);
    return () => window.clearTimeout(id);
  }, [paired]);

  useEffect(() => {
    if (!paired) {
      setTopics([]);
      setTopic("");
      return;
    }
    const id = conversationId();
    setTopics([id]);
    setTopic(id);
  }, [paired]);

  useEffect(() => {
    if (!native) return;
    let live = true;
    void (async () => {
      try {
        const token = await pc.sessionLoad();
        if (!live) return;
        if (typeof token !== "string" || !token) {
          setRestoring(false);
          return;
        }
        adoptSession(token);
        await vayuApi.getSessionMe();
        if (!live) return;
        connect(true);
        await refreshSession();
        await load("command");
      } catch {
        if (!live) return;
        connect(false);
        endSession();
        await pc.sessionClear().catch(() => {});
      } finally {
        if (live) setRestoring(false);
      }
    })();
    return () => {
      live = false;
    };
  }, []);

  function reset() {
    clearResearchFilters();
    endSession();
    releaseAccount();
    if (native) void pc.sessionClear().catch(() => {});
    signIn.current += 1;
    running.current = false;
    setBusy(false);
    status("");
    work.current = null;
    connect(false);
    setSession(null);
    setPaletteOpen(false);
    setHistory(NO_WORK);
    setAudit([]);
    setSecurity(null);
    setReminders([]);
    setHistoryReady(false);
    setReminderReady(false);
    setMemory({ preferences: [], contacts: [], projects: [], routines: [], memory_enabled: true });
    setPermissions([]);
    setRoutines([]);
    setInput("");
    recognized.current = "";
    textModelConsented.current = false;
    editingCorrection.current = false;
    setReviewingCorrection(false);
    setAttachmentNote("");
    setAttachmentName("");
    if (attachField.current) attachField.current.value = "";
    setMode(settings.defaultMode);
    setHeldMode(null);
    setEngineModes([]);
    setActiveModel(null);
    setModelKnown(false);
    setPairedDevices(null);
    setEngineTools(null);
    setCapabilityFailed(false);
    setHidePrivate(false);
    setTaskFilter("all");
    measure("");
    setSessionLatency((old) => ({ ui: [], phase: [], speech: [], tts: [], tool: [], partial: [], final: [], windowMs: old.windowMs }));
    partialSeen.current = null;
    finalSeen.current = null;
    speechTimingSeen.current = "";
    ttsStarted.current = 0;
    edit("");
    key("");
    search("");
    preview("");
    remind([]);
    pendingReminder.current = null;
    voice.stop();
    setTab("command");
    retry.current = { text: "", id: "" };
    setTaskUpdate("");
    setTaskUpdateCount(0);
    setTaskUpdateId("");
    setRevealTask("");
    lastTaskNotice.current = "";
  }

  async function run(fn: () => Promise<void>) {
    if (running.current) return;
    const mine = signIn.current;
    running.current = true;
    setBusy(true);
    notice("");
    try {
      await fn();
      if (mine === signIn.current) setOffline(false);
    } catch (e) {
      if (mine !== signIn.current) return;
      if (e instanceof ApiError && [401, 426].includes(e.code)) reset();
      if (e instanceof TypeError) setOffline(true);
      notice(
        e instanceof TypeError
          ? copy.engineUnreachableNotice
          : e instanceof DOMException && e.name === "TimeoutError"
            ? copy.requestTimedOutNotice
            : e instanceof DOMException
              ? copy.requestInterruptedNotice
              : e instanceof Error
                ? e.message
                : copy.requestFailedNotice,
      );
      // A failed pair disables Connect, which drops keyboard focus onto the page.
      if (!paired) window.setTimeout(() => pairKey.current?.focus(), 0);
    } finally {
      if (mine === signIn.current) {
        running.current = false;
        setBusy(false);
        status("");
        work.current = null;
      }
    }
  }

  async function load(page = tab) {
    const mine = signIn.current;
    // The floating control shows the current task whichever page is open.
    await showTasks();
    if (mine !== signIn.current) return;
    if (page === "command") {
      const reminders = await vayuApi.listReminders();
      if (mine !== signIn.current) return;
      setReminders(reminders);
      setReminderReady(true);
    }
    if (page === "audit") {
      const audit = await vayuApi.listAudit();
      if (mine !== signIn.current) return;
      setAudit(audit.slice(0, 100));
    }
    if (page === "security") {
      const security = await vayuApi.getSecurityStatus();
      if (mine !== signIn.current) return;
      setSecurity(security);
      try {
        const devices = await vayuApi.listDevices();
        if (mine !== signIn.current) return;
        setPairedDevices((Array.isArray(devices) ? devices : []).filter(
          (device) => !device.account_id || !session?.account_id || device.account_id === session.account_id,
        ));
      } catch {
        if (mine !== signIn.current) return;
      }
    }
    if (page === "command" || page === "security") {
      const permissions = await vayuApi.listPermissions();
      if (mine !== signIn.current) return;
      setPermissions(permissions);
    }
    if (page === "memory" || page === "settings") {
      const data = await vayuApi.getMemory();
      if (mine !== signIn.current) return;
      setMemory(data);
      setRoutines(data.routines);
    }
    if (paired) await refreshEngineLanguages();
  }

  function change(fn: () => Promise<unknown>, restoreComposer = false) {
    void run(async () => {
      await fn();
      await load();
    }).then(() => {
      if (restoreComposer) window.setTimeout(() => field.current?.focus(), 60);
    });
  }

  function navigate(page: Tab) {
    if (running.current) return;
    if (page !== "settings") voice.stop();
    preview("");
    setTab(page);
    void run(() => load(page));
  }

  function cancel() {
    work.current?.abort();
    voice.stop();
    preview("");
    window.dispatchEvent(new Event("vayu-stop"));
  }

  function stopTask(taskId?: string) {
    const id =
      taskId ??
      (focus.kind === "running"
        ? focus.task.task_id
        : history.tasks.find((task) => task.status === "executing")?.task_id);
    cancel();
    if (!id || !paired) {
      window.setTimeout(() => field.current?.focus(), 60);
      return;
    }
    const mine = signIn.current;
    void vayuApi
      .cancelTask(id)
      .then((task) => {
        if (mine !== signIn.current) return;
        setHistory((old) => answered(old, task));
        void showTasks().catch(lostSession);
      })
      .catch((e) => {
        if (mine !== signIn.current) return;
        lostSession(e);
        if (e instanceof ApiError && [401, 426].includes(e.code)) return;
        notice(
          e instanceof TypeError
            ? copy.engineUnreachableNotice
            : e instanceof Error
              ? e.message
              : copy.requestFailedNotice,
        );
      })
      .finally(() => {
        if (mine === signIn.current) window.setTimeout(() => field.current?.focus(), 60);
      });
    window.setTimeout(() => field.current?.focus(), 60);
  }

  useEffect(() => {
    if (!paletteOpen) return;
    let live = true;
    setPcUnavailable(copy.checkingPc);
    vayuApi
      .getCapabilities()
      .then(({ tools }) => {
        const tool = tools.find((t) => t.id === "desktop.control");
        if (!live) return;
        setPcUnavailable(
          tool?.status !== "available"
            ? tool?.reason || copy.pcControlUnavailable
            : tool.granted
              ? ""
              : copy.grantPcControl,
        );
      })
      .catch(() => live && setPcUnavailable(copy.couldntCheckPc));
    return () => {
      live = false;
    };
  }, [paletteOpen, copy.checkingPc, copy.pcControlUnavailable, copy.grantPcControl, copy.couldntCheckPc]);

  useEffect(() => {
    const shortcut = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (paletteOpen || approvalOpen) return;
        if (voice.phase === "Listening" || voice.micActive) cancel();
        else stopTask();
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && paired) {
        e.preventDefault();
        navigate("command");
        window.setTimeout(() => field.current?.focus(), 60);
      }
      if (
        (e.ctrlKey || e.metaKey) &&
        e.shiftKey &&
        e.key.toLowerCase() === "v" &&
        paired
      ) {
        e.preventDefault();
        toggleOrb();
      }
      if (
        (e.ctrlKey || e.metaKey) &&
        e.shiftKey &&
        e.key.toLowerCase() === "p" &&
        paired
      ) {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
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
  }, [paired, tab, settings, pcControl.status, paletteOpen, approvalOpen, history, voice.phase, voice.micActive]);

  useEffect(() => {
    if (!alarms.length && !reminders.some((r) => r.status === "scheduled")) return;
    const id = setInterval(() => clock(Date.now()), 1000);
    return () => clearInterval(id);
  }, [alarms, reminders]);

  async function startDictation() {
    if (voice.phase === "Listening") return voice.end.current();
    if (!granted("voice.microphone")) {
      return notice(copy.enableMicNotice);
    }
    notice("");
    preview("");
    if (input.trim() && !confirm(copy.replaceDraftConfirm)) return;
    // Keep the typed draft until recognition actually produces text. Mute,
    // missing devices, denial and a declined cloud prompt must leave typing intact.
    if (paired) await refreshEngineLanguages();
    void voice.listen();
  }

  const modeName = (value: AgentMode) =>
    value === "ask"
      ? copy.modeAsk
      : value === "plan"
        ? copy.modePlan
        : value === "research"
          ? copy.modeResearch
          : copy.modeAgent;

  const ideaReason = (name: (typeof ideas)[number][0]) => {
    if (capabilityFailed || engineTools === null) return copy.suggestionsNeedInventory;
    const needs =
      name === "ideaNote"
        ? ["note", "memory"]
        : name === "ideaEvent"
          ? ["calendar"]
          : name === "ideaRemind"
            ? ["remind"]
            : ["search", "browser", "research"];
    const tool = engineTools.find((item) => needs.some((part) => item.id.toLowerCase().includes(part) || item.label.toLowerCase().includes(part)));
    if (!tool) return copy.noToolsListed;
    if (tool.status === "permission_required" || tool.reason === "permission_required") return copy.permissionRequired;
    if (tool.status !== "available") return tool.reason || tool.status.replaceAll("_", " ");
    if (name === "ideaSearch" && !granted("browser.research")) return copy.enableBrowserLinks;
    if (name === "ideaEvent" && !granted("calendar.events")) return copy.permissionRequired;
    if (tool.granted === false) return copy.permissionRequired;
    return "";
  };
  const modeNotice = (value: AgentMode) =>
    value === "ask"
      ? copy.modeAskNotice
      : value === "plan"
        ? copy.modePlanNotice
        : value === "research"
          ? copy.modeResearchNotice
          : copy.modeAgentNotice;
  const modeBusy =
    busy ||
    focus.kind === "running" ||
    focus.kind === "review" ||
    focus.kind === "waiting";
  const modeReason = (value: AgentMode) => {
    const row = engineModes.find((item) => item.id === value);
    if (!row || row.status === "available") return "";
    return row.reason || row.status;
  };

  function chooseMode(next: AgentMode) {
    const reason = modeReason(next);
    if (reason) {
      notice(fillCopy(copy.modeUnavailable, { mode: modeName(next), reason }));
      return;
    }
    if (next === mode) {
      setHeldMode(null);
      notice(modeNotice(next));
      return;
    }
    if (modeBusy) {
      setHeldMode(next);
      notice(fillCopy(copy.modeHeldNotice, { mode: modeName(next) }));
      return;
    }
    setHeldMode(null);
    setMode(next);
    notice(modeNotice(next));
  }

  useEffect(() => {
    if (!heldMode || modeBusy) return;
    const next = heldMode;
    setHeldMode(null);
    setMode(next);
    notice(modeNotice(next));
  }, [heldMode, modeBusy]);

  function submit(command?: string, requestMode = mode, replacing = false) {
    const pending = (command ?? input).trim();
    if (/\b(password|passcode|pin|otp|secret|seed phrase)\b\s*[:=]?\s*\S+/i.test(pending)) {
      notice(copy.secretNotSaved);
      setInput("");
      return;
    }
    const text = (command ?? input).trim();
    if (busy) {
      notice(copy.requestAlreadyRunning);
      return;
    }
    if (
      !text ||
      voice.phase === "Listening" ||
      voice.phase === "Understanding" ||
      [
        "Checking microphone",
        "Loading local speech",
        "Listening",
        "Understanding",
      ].includes(voice.phase)
    )
      return;
    if (offline) {
      notice(copy.engineUnreachableNotice);
      return;
    }
    if (!textModelConsented.current) {
      if (!confirm(copy.textModelConsent)) {
        notice(copy.textModelDeclined);
        return;
      }
      textModelConsented.current = true;
    }
    voice.stop();
    notice("");
    preview("");
    setKeptDraft(false);
    const pendingPlan = history.tasks.find((task) => task.status === "awaiting_confirmation" || task.status === "planned");
    if (!replacing && pendingPlan && requestMode === "agent") {
      if (!confirm(copy.replacePendingPlan)) return;
      void run(async () => {
        const mine = signIn.current;
        await vayuApi.cancelTask(pendingPlan.task_id);
        if (mine !== signIn.current) return;
        await load();
      }).then(() => submit(text, requestMode, true));
      return;
    }
    const reminder = text.match(
      /^remind me in (\d{1,4}) (seconds?|minutes?|hours?) to (.+)$/i,
    );
    if (reminder) {
      const duration =
        Number(reminder[1]) *
        ({ s: 1000, m: 60000, h: 3600000 }[reminder[2][0].toLowerCase()] || 0);
      if (!duration || duration > 86400000)
        return notice(copy.chooseReminderTime);
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
      const dueMs = Date.now() + duration;
      if (mode !== "agent") {
        const target = offline ? copy.reminderPreviewTab : copy.reminderPreviewAccount;
        return notice(
          fillCopy(copy.reminderPreview, {
            title: reminder[3],
            when: formatDisplayDateTime(dueMs, settings.displayLocale),
            tz,
            target,
          }),
        );
      }
      if (offline) {
        if (pendingReminder.current?.text === text)
          return notice(copy.checkRemindersAfterReconnect);
        remind((old) => [...old, {due: dueMs, text: reminder[3]}]);
        setInput("");
        return;
      }
      const pending = pendingReminder.current?.text === text
        ? pendingReminder.current
        : {text, due: dueMs, key: crypto.randomUUID()};
      pendingReminder.current = pending;
      void run(async () => {
        const mine = signIn.current;
        const item = await vayuApi.createReminder({
          title: reminder[3],
          due_at: new Date(pending.due).toISOString(),
          timezone: tz,
          private: settings.privateNotifications,
          idempotency_key: pending.key,
        });
        if (mine !== signIn.current || pendingReminder.current !== pending) return;
        pendingReminder.current = null;
        setReminders((prev) => [...prev.filter((r) => r.reminder_id !== item.reminder_id), item]);
        setInput((old) => old.trim() === text ? "" : old);
        notice(copy.reminderSaved);
      });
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
        return notice(copy.sensitiveSearchDisabled);
      if (!granted("browser.research"))
        return notice(copy.enableBrowserLinks);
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
    setHistory(acknowledged);
    void run(async () => {
      const mine = signIn.current;
      const controller = new AbortController();
      work.current = controller;
      if (retry.current.text !== text) {
        retry.current = { text, id: crypto.randomUUID() };
      }
      status(requestMode === "plan" ? "Planning" : requestMode === "ask" ? "Thinking" : "Understanding");
      try {
        const commandStarted = performance.now();
        let sawPhase = false;
        const result = await stream(
          text,
          retry.current.id,
          controller.signal,
          (nextPhase) => {
            if (!sawPhase) {
              sawPhase = true;
              const sample = Math.max(0, Math.round(performance.now() - commandStarted));
              setSessionLatency((old) => ({
                ...old,
                ui: [...old.ui, sample].slice(-40),
                phase: [...old.phase, sample].slice(-40),
              }));
            }
            status(nextPhase);
          },
          requestMode,
          actionDeviceRef.current,
        );
        if (mine !== signIn.current) return;
        if (controller.signal.aborted) throw new DOMException("Request interrupted.", "AbortError");
        if (!sawPhase) {
          const sample = Math.max(0, Math.round(performance.now() - commandStarted));
          setSessionLatency((old) => ({ ...old, ui: [...old.ui, sample].slice(-40) }));
        }
        if (result.task.status === "completed" && result.task.steps.some((step) => step.audit_entry_id)) {
          const sample = Math.max(0, Math.round(performance.now() - commandStarted));
          setSessionLatency((old) => ({ ...old, tool: [...old.tool, sample].slice(-40) }));
        }
        retry.current = { text: "", id: "" };
        editingCorrection.current = false;
        recognized.current = "";
        setReviewingCorrection(false);
        setHistory((old) => answered(old, result.task));
        if (settings.notifyTaskUpdates !== false && settings.doNotDisturb !== true) {
          const noticeKey = `${result.task.task_id}:${result.task.status}`;
          const muted =
            (result.task.status === "completed" && settings.muteCompletedNotices === true) ||
            ((result.task.status === "blocked") && settings.muteBlockedNotices === true) ||
            (result.task.status === "awaiting_confirmation" && settings.muteDecisionNotices === true) ||
            (result.task.status === "failed" && settings.muteFailedNotices === true);
          if (!muted && lastTaskNotice.current !== noticeKey) {
            const conceal = settings.privateNotifications !== false || hidePrivate || presenting;
            const title = conceal ? "" : result.task.normalized_input;
            if (result.task.status === "completed") {
              noticeScroll.current = window.scrollY;
              setTaskUpdate(title ? fillCopy(copy.taskUpdateDone, { title }) : copy.taskUpdatePrivate);
              setTaskUpdateCount((count) => count + 1);
              setTaskUpdateId(result.task.task_id);
              lastTaskNotice.current = noticeKey;
            } else if (result.task.status === "blocked" || result.task.status === "failed") {
              noticeScroll.current = window.scrollY;
              setTaskUpdate(title ? fillCopy(copy.taskUpdateBlocked, { title }) : copy.taskUpdatePrivate);
              setTaskUpdateCount((count) => count + 1);
              setTaskUpdateId(result.task.task_id);
              lastTaskNotice.current = noticeKey;
            } else if (result.task.status === "awaiting_confirmation") {
              noticeScroll.current = window.scrollY;
              setTaskUpdate(title ? fillCopy(copy.taskUpdateDecision, { title }) : copy.taskUpdatePrivate);
              setTaskUpdateCount((count) => count + 1);
              setTaskUpdateId(result.task.task_id);
              lastTaskNotice.current = noticeKey;
            }
          }
        }
        const returned = result.task.mode;
        const rank = { ask: 0, research: 0, plan: 1, agent: 2 };
        if (returned && (rank[returned] ?? 0) > (rank[requestMode] ?? 0)) {
          notice(fillCopy(copy.modeNotUpgraded, {
            returned: modeName(returned),
            requested: modeName(requestMode),
          }));
        }
        measure(
          formatDisplayNumber(result.engine, settings.displayLocale) +
            " ms engine · " +
            formatDisplayNumber(Math.max(0, result.total - result.engine), settings.displayLocale) +
            " ms transport & browser",
        );
        if (translationSource.current) {
          const preserved = preserveTranslation(translationSource.current, result.task.summary || "");
          if (preserved !== result.task.summary) {
            result.task.summary = preserved;
            setHistory((old) => answered(old, result.task));
            notice(copy.translationPreserved);
          }
          translationSource.current = "";
        }
        if (settings.autoSpeak && result.task.summary && !settings.micMuted) {
          ttsStarted.current = performance.now();
          voice.speak(hidePrivate || presenting ? copy.privatePreviewsHidden : spokenTaskText(result.task));
        }
        setInput("");
        setKeptDraft(false);
      } catch (e) {
        if (mine === signIn.current && !settings.retainDraftsOnError) {
          setInput((old) => (old.trim() === text ? "" : old));
          setKeptDraft(false);
        } else if (mine === signIn.current) {
          setKeptDraft(true);
        }
        throw e;
      }
    });
  }

  // Derive authoritative floating orb state from real session state (R11.04)
  const orbState: OrbState = offline
    ? "offline"
    : voice.phase === "Listening" && input.trim()
      ? "transcribing"
      : voice.phase === "Listening" || voice.phase === "Testing mic"
      ? "listening"
      : voice.phase === "Understanding"
        ? "transcribing"
        : voice.phase === "Speaking"
          ? "speaking"
          : voice.phase === "Paused"
            ? "paused"
            : pcControl.current || focus.kind === "running"
              ? "executing"
            : busy
              ? mode === "plan"
                ? "planning"
                : phase === "Executing"
                  ? "executing"
                  : "thinking"
              : focus.kind === "review" || focus.kind === "waiting"
                ? "awaiting_approval"
                : focus.kind !== "result"
                  ? "idle"
                  : focus.task.status === "completed"
                    ? "completed"
                    : focus.task.status === "cancelled"
                      ? "stopped"
                      : focus.task.status === "planned"
                        ? "idle"
                        : focus.task.status === "uncertain"
                          ? "paused"
                          : "error";

  const openChoice = focus.task?.layout?.targets.find((t) => !t.chosen);
  const swapSides = (task: Work["tasks"][number]) =>
    vayuApi.editTaskPlan(task.task_id, {
      parameters: { side: task.layout?.targets[0].side === "left" ? "right" : "left" },
    });

  useNativeOrb(
    {
      paired,
      state: orbState,
      busy,
      micActive: voice.micActive,
      text: presenting
        ? copy.presentationOrbHidden
        : link
          ? copy.openVayuForLink
          : message ||
            (voice.phase ? phaseLabel(copy, voice.phase) : "") ||
            phase ||
            input ||
            focus.task?.summary ||
            (focus.kind === "waiting"
              ? copy.earlierRequestWaiting
              : copy.idlePrompt),
      approval:
        !presenting && focus.kind === "review" && focus.task.approval_id
          ? {
              id: focus.task.approval_id,
              prompt: focus.task.summary,
              note: focus.task.note ?? "",
              editable: !!focus.task.layout,
            }
          : null,
      choice:
        !presenting && focus.kind === "review" && openChoice
          ? { task: focus.task.task_id, prompt: focus.task.summary, options: openChoice.choices }
          : null,
      undo: focus.kind === "result" && focus.task.undoable ? focus.task.task_id : null,
      pcEnabled: pcControl.status?.enabled ?? false,
      dark,
      reducedMotion: settings.reducedMotion || systemReducedMotion,
      textScale: settings.textScale,
      highContrast: settings.highContrast,
      displayLocale: settings.displayLocale,
    },
    (action) => {
      if (!paired) return;
      if (action.type === "send") submit(action.text);
      else if (action.type === "dictate") startDictation();
      else if (action.type === "stop") {
        // Listening Stop cancels capture, matching the in-page orb. It does not finish into Understanding.
        // A running task is cancelled only when listening is not the active capture.
        if (voice.phase === "Listening" || voice.micActive) voice.stop();
        else stopTask(focus.kind === "running" ? focus.task.task_id : undefined);
      } else if (action.type === "seen") {
        setHistory(acknowledged);
      } else if (action.type === "approve" || action.type === "decline") {
        // Only the request that was on screen can be answered.
        const { task } = focus;
        if (focus.kind !== "review" || !task || task.approval_id !== action.id) return;
        change(() =>
          vayuApi.confirmTask(task.task_id, action.type === "approve", {
            approval_id: task.approval_id,
            plan_version: task.plan_version,
            approval_digest: task.approval_digest,
          }),
        );
      } else if (action.type === "swap") {
        const { task } = focus;
        if (task?.approval_id === action.id) change(() => swapSides(task));
      } else if ("id" in action && focus.task?.task_id === action.id) {
        if (action.type === "choose")
          change(() =>
            vayuApi.editTaskPlan(action.id, { parameters: { window: action.window } }),
          );
        else if (action.type === "dismiss") change(() => vayuApi.cancelTask(action.id));
        else change(() => vayuApi.undoTask(action.id));
      }
    },
  );

  function toggleOrb() {
    if (native) void pc.orb(!pcControl.status?.orb_visible);
    else updateSettings({ ...settings, orbEnabled: !settings.orbEnabled });
  }

  const rootAttrs = {
    "data-dark": dark,
    "data-density": settings.density,
    "data-text-scale": String(settings.textScale),
    "data-contrast": settings.highContrast ? "high" : "normal",
    "data-reduced-motion": settings.reducedMotion || systemReducedMotion ? "true" : "false",
  };

  const toggle = (
    <button
      aria-label={copy.switchTheme}
      onClick={() => updateSettings({ ...settings, theme: dark ? "light" : "dark" })}
    >
      {dark ? <Sun aria-hidden="true" /> : <Moon aria-hidden="true" />}
      <span>{copy.switchTheme}</span>
    </button>
  );

  const brand = (
    <strong className="brand">
      <VayuMark />
      VAYU
    </strong>
  );

  const alert = message && <p role="alert">{message}</p>;

  if (restoring)
    return (
      <main className="gate" {...rootAttrs}>
        <section className="hero">
          {landscape}
          {brand}
          <h1>{copy.restoringSessionTitle}</h1>
          <p role="status">{copy.restoringSessionHelp}</p>
        </section>
      </main>
    );

  if (!paired)
    return (
      <main className="gate" {...rootAttrs}>
        <section className="hero">
          {landscape}
          {brand}
          <h1>{copy.pairTitle}</h1>
          <p>{copy.pairSubtitle}</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = e.currentTarget;
              const secret = String(new FormData(f).get("secret") || "").trim();
              if (!secret) {
                setPairError(copy.pairingKeyRequired);
                pairKey.current?.focus();
                return;
              }
              setPairError("");
              f.reset();
              void run(async () => {
                await pair(secret);
                if (native) {
                  const token = sessionToken();
                  if (token) await pc.sessionSave(token);
                }
                connect(true);
                await refreshSession();
                await load("command");
              });
            }}
          >
            <input
              ref={pairKey}
              aria-label={copy.pairingKey}
              aria-invalid={pairError ? "true" : undefined}
              aria-describedby={pairError ? "pairing-key-error" : undefined}
              type="password"
              name="secret"
              autoComplete="off"
              placeholder={copy.pairingKey}
            />
            <button className="primary" disabled={busy}>
              {busy ? copy.connecting : copy.connect}
            </button>
          </form>
          {pairError && <p id="pairing-key-error" role="alert">{pairError}</p>}
          {alert}
          <small>
            {copy.unsavedKeyNote}
          </small>
        </section>
        {toggle}
      </main>
    );

  const topicTasks = tasks.filter((t) => {
    if (!topic || topics.length === 0) return true;
    if (t.session_id === topic) return true;
    return !topics.includes(t.session_id) && topic === topics[0];
  });
  const visibleTasks = topicTasks
    .filter((t) => !session || !t.account_id || t.account_id === session.account_id)
    .filter((t) =>
      taskFilter === "all"
        ? true
        : taskFilter === "completed"
          ? t.status === "completed"
          : t.status !== "completed",
    )
    .filter((t) => dateFilter === "all" || t.created_at.slice(0, 10) === new Date().toISOString().slice(0, 10))
    .filter((t) => deviceFilter === "all" || t.active_device === deviceFilter)
    .filter((t) => {
      const key = session ? `${session.account_id}:${t.task_id}` : "";
      const archived = key ? settings.archivedTasks.includes(key) : false;
      return showArchived ? archived : !archived;
    })
    .filter((t) => {
      const needle = query.toLowerCase();
      const key = session ? `${session.account_id}:${t.task_id}` : "";
      const title = key ? settings.taskTitles[key] || "" : "";
      return (t.normalized_input + " " + t.summary + " " + t.created_at + " " + title)
        .toLowerCase()
        .includes(needle);
    })
    .sort((a, b) => {
      const account = session?.account_id || "";
      const pin = (task: typeof a) => settings.pinnedTasks.includes(`${account}:${task.task_id}`) ? 0 : 1;
      return pin(a) - pin(b);
    });

  return (
    <div className="shell" {...rootAttrs}>
      <aside>
        {brand}
        <nav aria-label={copy.primaryNavigation}>
          {tabs.map(([id, , Icon]) => (
            <button
              key={id}
              disabled={busy}
              aria-current={tab === id ? "page" : undefined}
              onClick={() => navigate(id)}
            >
              <Icon aria-hidden="true" />
              <span>{navLabel(copy, id)}</span>
            </button>
          ))}
        </nav>
        <footer>
          <ShieldCheck aria-hidden="true" /> {copy.singleOwnerSession}
        </footer>
      </aside>
      <main>
        <header>
          <b>{navLabel(copy, tab)}</b>
          <span className="grow" />
          <small role="status">{offline ? copy.statusOffline : busy ? copy.statusWorking : copy.statusPaired}</small>
          <button
            aria-label={copy.openCommandPalette}
            title={copy.paletteTitleHint}
            onClick={() => setPaletteOpen(true)}
          >
            <Command aria-hidden="true" />
            <span>{copy.openCommandPalette}</span>
          </button>
          <button
            aria-label={copy.toggleFloatingOrb}
            title={copy.floatingOrb}
            onClick={toggleOrb}
          >
            <Sparkles aria-hidden="true" />
            <span>{copy.toggleFloatingOrb}</span>
          </button>
          <button
            aria-label={copy.refresh}
            disabled={busy}
            onClick={() => navigate(tab)}
          >
            <RefreshCw aria-hidden="true" />
            <span>{copy.refresh}</span>
          </button>
          {toggle}
          <button
            aria-label={copy.disconnect}
            disabled={busy}
            onClick={() => {
              if (confirm(copy.disconnectConfirm))
                void run(async () => {
                  const told = await vayuApi.logout().then(
                    () => true,
                    () => false,
                  );
                  reset();
                  if (!told)
                    notice(copy.signedOutUnconfirmed);
                });
            }}
          >
            <LogOut aria-hidden="true" />
            <span>{copy.disconnect}</span>
          </button>
        </header>

        {alert}
        {taskUpdate && (
          <div>
            <p role="status" aria-label={copy.notifyTaskUpdates} data-notice-count={taskUpdateCount}>{taskUpdate}</p>
            <p className="vayu-muted">{copy.taskUpdateDelivery}</p>
            {taskUpdateId && (
              <button
                type="button"
                onClick={() => {
                  setTab("command");
                  setTaskFilter("all");
                  setDateFilter("all");
                  setDeviceFilter("all");
                  search("");
                  setShowArchived(false);
                  if (hidePrivate || presenting) {
                    notice(copy.notifiedTaskHidden);
                    return;
                  }
                  setRevealTask(taskUpdateId);
                }}
              >
                {copy.openNotifiedTask}
              </button>
            )}
          </div>
        )}

        {(voice.phase === "Listening" || voice.micActive) && (
          <p className="vayu-muted" role="status">{copy.micCaptureActive}</p>
        )}

        {reminders.filter((r) => r.status === "scheduled" && now >= Date.parse(r.due_at_utc)).map((r) => (
          <article role="status" key={r.reminder_id}>
            <Bell aria-hidden="true" /> {copy.dueNow} · {r.private || settings.privateNotifications ? copy.privateReminderAlert : r.title}{settings.micMuted ? ` · ${copy.reminderMuted}` : ""}
            <button disabled={busy} onClick={() => change(async () => {
              const mine = signIn.current;
              const updated = await vayuApi.updateReminder(r.reminder_id, {status: "completed"});
              if (mine !== signIn.current) return;
              setReminders((old) => old.map((entry) => entry.reminder_id === updated.reminder_id ? updated : entry));
            })}>{copy.dismissReminder}</button>
          </article>
        ))}
        {alarms.map((a, i) => (
          <article role="status" key={a.due}>
            <Bell aria-hidden="true" />{" "}
            {fillCopy(copy.reminderAlarm, {
              when: now >= a.due ? copy.dueNow : formatDisplayTime(a.due, settings.displayLocale),
              title: settings.privateNotifications ? copy.privateReminderAlert : a.text,
              scope: copy.onlyInThisTab,
            })}{" "}
            <button onClick={() => remind(alarms.filter((_, j) => i !== j))}>
              {copy.dismissReminder}
            </button>
          </article>
        ))}

        {tab === "command" && (
          <>
            {showOnboarding && (
              <OnboardingCard
                locale={settings.displayLocale}
                onFinish={() => {
                  setShowOnboarding(false);
                  updateSettings({ ...settings, onboardingCompleted: true });
                  window.setTimeout(() => {
                    const active = document.activeElement;
                    if (active && active !== document.body && active !== document.documentElement) return;
                    field.current?.focus();
                  }, 0);
                }}
                onSkip={() => {
                  setShowOnboarding(false);
                  updateSettings({ ...settings, onboardingCompleted: true });
                  window.setTimeout(() => {
                    const active = document.activeElement;
                    if (active && active !== document.body && active !== document.documentElement) return;
                    field.current?.focus();
                  }, 0);
                }}
                onTestMic={() => void voice.testMicrophone()}
                micLevel={voice.level}
                micActive={voice.micActive}
                providers={onboardingProviders}
                onTrySample={(sample) => {
                  setInput(sample);
                  field.current?.focus();
                }}
              />
            )}

            <section className="hero">
              {landscape}
              <div className="row hero-top">
                <div className="label">
                  <AudioLines aria-hidden="true" /> {copy.voiceAssistantLabel}
                </div>
                <span className="grow" />
                <div className="mode-switch" role="group" aria-label={copy.agentModeGroup}>
                  {(["ask", "plan", "agent", "research"] as AgentMode[]).map((m) => {
                    const reason = modeReason(m);
                    return (
                    <button
                      key={m}
                      type="button"
                      aria-pressed={mode === m}
                      aria-disabled={reason ? true : undefined}
                      className={mode === m ? "active" : ""}
                      disabled={!!reason}
                      title={reason || undefined}
                      onClick={() => chooseMode(m)}
                    >
                      {modeName(m)}
                    </button>
                    );
                  })}
                </div>
              </div>
              <small aria-label={copy.composerMode}>{modeName(mode)}</small>
              <small aria-label={copy.composerStatus}>
                {[
                  modeName(mode),
                  modelKnown && activeModel
                    ? fillCopy(copy.modelStatus, { model: activeModel })
                    : copy.modelStatusUnavailable,
                  native
                    ? pcControl.status
                      ? pcControl.status.enabled
                        ? copy.pcControlOn
                        : copy.pcControlOff
                      : copy.pcStatusUnavailable
                    : copy.deviceThisSession,
                  pairedDevices === null
                    ? copy.deviceStatusUnavailable
                    : pairedDevices.length === 0
                      ? copy.composerNoPairedDevice
                      : fillCopy(copy.devicePairedCount, { count: pairedDevices.length }),
                ].join(" · ")}
              </small>
              {!native && <p role="status">{copy.browserNativeMissing}</p>}
              {heldMode && (
                <small role="status">{fillCopy(copy.modeHeldNotice, { mode: modeName(heldMode) })}</small>
              )}
              {engineModes.some((item) => item.status !== "available") && (
                <small role="status">
                  {engineModes
                    .filter((item) => item.status !== "available")
                    .map((item) =>
                      fillCopy(copy.modeUnavailable, {
                        mode: modeName((["ask", "plan", "agent", "research"] as AgentMode[]).includes(item.id as AgentMode) ? (item.id as AgentMode) : "agent"),
                        reason: item.reason || item.status,
                      }),
                    )
                    .join(" ")}
                </small>
              )}

              <h1 aria-live="polite">
                {(voice.phase ? phaseLabel(copy, voice.phase) : "") || phase || copy.idlePrompt}
              </h1>
              <p className="vayu-muted" role="status">
                {copy.assistantState}: {
                  voice.phase === "Listening" && input.trim()
                    ? copy.stateTranscribing
                    : voice.phase === "Listening"
                      ? copy.stateListening
                      : voice.phase === "Understanding"
                        ? copy.stateTranscribing
                      : voice.phase === "Speaking"
                        ? copy.phaseSpeaking
                      : voice.phase === "Paused"
                        ? copy.phasePaused
                      : phase === "Thinking"
                        ? copy.stateThinking
                        : phase === "Planning"
                          ? copy.statePlanning
                          : copy.stateIdle
                }
              </p>

              {voice.phase && (
                <div className="row">
                  <button onClick={voice.stop}>
                    <Square aria-hidden="true" /> {copy.stop}
                  </button>
                  {(voice.phase === "Speaking" || voice.phase === "Listening" || voice.phase === "Testing mic") && (
                    <button onClick={voice.pause}>{copy.pause}</button>
                  )}
                  {voice.phase === "Paused" && (
                    <button onClick={voice.resume}>{copy.resume}</button>
                  )}
                </div>
              )}

              <p className="vayu-muted" role="status">
                {copy.captureState}: {
                  voice.speechError || voice.captureFailed
                    ? copy.captureError
                    : voice.phase === "Paused"
                      ? copy.capturePaused
                      : voice.phase === "Understanding"
                        ? copy.captureFinalizing
                        : voice.decoding
                          ? copy.captureDecoding
                          : voice.phase === "Listening"
                            ? copy.captureListening
                            : voice.phase === "Checking microphone" || voice.phase === "Loading local speech"
                              ? copy.captureStarting
                              : copy.captureIdle
                }
              </p>
              {(voice.phase === "Listening" || voice.decoding) && (
                <p className="vayu-muted" role="status">{copy.silencePolicy}</p>
              )}
              {voice.clipping && (
                <p className="vayu-muted" role="status">{copy.clippingDetected}</p>
              )}
              {voice.captureFormat && (voice.phase === "Listening" || voice.micActive) && (
                <p className="vayu-muted" role="status">{copy.captureFormat}: {voice.captureFormat}</p>
              )}
              {voice.recognitionFormat && (voice.phase === "Listening" || voice.micActive) && (
                <p className="vayu-muted" role="status">{voice.recognitionFormat}</p>
              )}
              {voice.frameClock && (voice.phase === "Listening" || voice.micActive) && (
                <p className="vayu-muted" role="status">{voice.frameClock}</p>
              )}
              {(voice.phase === "Listening" || voice.micActive) && (
                <div
                  className="meter-bar"
                  role="meter"
                  aria-label={copy.settingsMicMeter}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={Math.round(Math.min(1, voice.level) * 100)}
                >
                  <div
                    className="meter-fill"
                    style={{ width: `${Math.round(Math.min(1, voice.level) * 100)}%` }}
                  />
                </div>
              )}
              {voice.lastEnd === "manual" && (
                <p className="vayu-muted" role="status">{copy.endManual}</p>
              )}
              {voice.lastEnd === "finish" && (
                <p className="vayu-muted" role="status">{copy.endFinish}</p>
              )}
              {voice.lastEnd === "silence" && (
                <p className="vayu-muted" role="status">{copy.endSilence}</p>
              )}
              {settings.micMuted && (
                <p className="vayu-muted" role="status">{copy.micMutedStatus}</p>
              )}
              {settings.voiceMode === "hands_free" &&
                settings.handsFreeConsented &&
                (voice.phase === "Listening" || voice.micActive) && (
                <p className="vayu-muted" role="status">{copy.handsFreeMicOn}</p>
              )}
              {["Listening", "Understanding"].includes(voice.phase) && (
                <canvas
                  width="480"
                  height="70"
                  aria-label={copy.liveMicActivity}
                  ref={voice.canvas}
                />
              )}

              <section aria-label={copy.homeRegion}>
                <small>{copy.homeRecent}</small>
                {maskPrivate || visibleTasks.length === 0 ? (
                  <p className="vayu-muted">{copy.homeNoRecent}</p>
                ) : (
                  <ul>
                    {visibleTasks.slice(0, 3).map((task) => (
                      <li key={task.task_id}>{task.normalized_input || task.raw_input || task.task_id}</li>
                    ))}
                  </ul>
                )}
              </section>
              {visibleTasks.some((task) => task.status === "executing") && (
                <p className="vayu-muted" role="status">{copy.runningWork}</p>
              )}
              {visibleTasks.some((task) => task.status === "awaiting_confirmation") && (
                <p className="vayu-muted" role="status">{copy.pendingApproval}</p>
              )}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  submit();
                }}
              >
                <label className="attach">
                  <span>{copy.attachFile}</span>
                  <input
                    ref={attachField}
                    type="file"
                    aria-label={copy.attachFile}
                    disabled={busy}
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (!file) return;
                      setAttachmentName(file.name);
                      if (file.size > 5 * 1024 * 1024) {
                        setAttachmentNote(copy.attachmentTooLarge);
                        return;
                      }
                      void vayuApi
                        .inspectAttachment({
                          filename: file.name,
                          content_type: file.type || "application/octet-stream",
                          size_bytes: file.size,
                        })
                        .then((result) => {
                          setAttachmentNote(
                            result.supported
                              ? `${file.name} · ${copy.attachmentReady}`
                              : result.message || copy.attachmentUnsupported,
                          );
                        })
                        .catch(() => setAttachmentNote(copy.attachmentInspectFailed));
                    }}
                  />
                </label>
                <span className="dictate-control">
                  <button
                    className="mic"
                    aria-label={
                      voice.phase === "Listening" ? copy.finishDictation : copy.dictate
                    }
                    type="button"
                    disabled={busy}
                    onClick={startDictation}
                  >
                    <Mic aria-hidden="true" />
                  </button>
                  {(voice.phase === "Listening" || voice.micActive) && (
                    <small role="status">{copy.dictateListeningStatus}</small>
                  )}
                </span>
                <textarea
                  ref={field}
                  rows={1}
                  aria-label={copy.commandLabel}
                  placeholder={copy.commandPlaceholder}
                  value={input}
                  className={maskPrivate ? "private-input" : undefined}
                  maxLength={1500}
                  onChange={(e) => {
                    voice.stop();
                    if (recognized.current) editingCorrection.current = true;
                    setInput(e.target.value);
                    preview("");
                  }}
                  onKeyDown={(e) => {
                    if (sendsOnEnter(e)) submit();
                  }}
                />
                {work.current ? (
                  <>
                    <button type="button" onClick={() => { cancel(); window.setTimeout(() => field.current?.focus(), 60); }}>
                      {copy.stop}
                    </button>
                    <button type="button" onClick={() => { cancel(); window.setTimeout(() => field.current?.focus(), 60); }}>
                      {copy.cancel}
                    </button>
                  </>
                ) : (
                  <button
                    type="button"
                    aria-label={copy.send}
                    className="primary"
                    onClick={() => submit()}
                    disabled={
                      busy || !input.trim() || voice.phase === "Listening"
                    }
                  >
                    <ArrowUp aria-hidden="true" />
                  </button>
                )}
              </form>
              {!work.current && (busy || !input.trim() || voice.phase === "Listening") && (
                <p className="vayu-muted" role="status">
                  {voice.phase === "Listening" ? copy.sendNeedsDictationEnd : copy.sendNeedsText}
                </p>
              )}
              {keptDraft && input.trim() && (
                <p className="vayu-muted" role="status">{copy.requestKeptDraft}</p>
              )}
              <p className="vayu-muted">{copy.transcriptStayLocal}</p>
              {mixedScript(input) && (
                <p className="vayu-muted" role="status">{copy.mixedLanguageNote}</p>
              )}
              {reviewingCorrection && (
                <p className="vayu-muted" role="status" aria-live={recognitionFinal ? "polite" : "off"}>
                  <span>
                    {recognitionFinal ? copy.recognitionFinal : copy.recognitionPartial} {copy.reviewRecognizedText}
                    {recognitionConfidence !== null
                      ? ` ${fillCopy(copy.recognitionConfidence, { value: formatDisplayNumber(recognitionConfidence, settings.displayLocale, 2) })}`
                      : ""}
                  </span>
                  {" "}
                  {voice.partialMs !== null && (
                    <span className="vayu-muted">{copy.firstPartialLatency}: {formatDisplayNumber(voice.partialMs, settings.displayLocale)} ms</span>
                  )}
                  {voice.finalMs !== null && (
                    <span className="vayu-muted"> {copy.finalTranscriptLatency}: {formatDisplayNumber(voice.finalMs, settings.displayLocale)} ms</span>
                  )}
                  {(voice.partialMs !== null || voice.finalMs !== null) && (
                    <span className="vayu-muted"> {copy.recognitionLatencyNote}</span>
                  )}
                  {voice.recognitionSession > 0 && (
                    <span className="vayu-muted"> {copy.recognitionSessionLabel}: {voice.recognitionSession} · {copy.recognitionSequenceLabel}: {voice.recognitionSeq}</span>
                  )}
                  {" "}
                  <button
                    type="button"
                    onClick={() => {
                      voice.stop();
                      recognized.current = "";
                      editingCorrection.current = false;
                      setReviewingCorrection(false);
                      setInput("");
                      preview("");
                    }}
                  >
                    {copy.deleteTranscript}
                  </button>
                </p>
              )}
              {voice.fallbackReady && (
                <div className="row fine" role="status">
                  <span>{copy.speechFallbackHelp}</span>
                  <button type="button" onClick={() => void voice.listen(true)}>
                    {copy.useBrowserSpeech}
                  </button>
                </div>
              )}
              {attachmentName && (
                <div className="row fine" role="status">
                  <span>{attachmentNote || attachmentName}</span>
                  <button
                    type="button"
                    onClick={() => {
                      setAttachmentName("");
                      setAttachmentNote("");
                      if (attachField.current) attachField.current.value = "";
                    }}
                  >
                    {copy.removeAttachment}
                  </button>
                </div>
              )}

              <div className="row fine">
                <select
                  aria-label={copy.speechLanguage}
                  disabled={!!voice.phase}
                  value={voice.lang}
                  onChange={(e) => voice.setLang(e.target.value)}
                >
                  {SPEECH_LANGUAGES.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
                <small>
                  {copy.speechLanguageSelected}: {SPEECH_LANGUAGES.find(([value]) => value === voice.lang)?.[1] || voice.lang}
                  {" · "}
                  {copy.recognitionLanguage}: {voice.recognitionLocale || recognitionLang(voice.lang)}
                  {" · "}
                  {voice.engineLanguage
                    ? `${copy.engineLanguageSelected}: ${voice.engineLanguage}`
                    : copy.engineLanguageNotReported}
                  {" · "}
                  {copy.languageIdUnverified} {copy.recognitionNotPerfect}
                </small>
                <small>
                  {mode === "ask"
                    ? copy.modeHelpAsk
                    : mode === "plan"
                      ? copy.modeHelpPlan
                      : mode === "agent"
                        ? copy.modeHelpAgent
                        : voice.lang === "quick"
                          ? copy.modeHelpQuick
                          : copy.modeHelpReview}
                </small>
                <span className="grow" />
                <kbd>{copy.composerShortcuts}</kbd>
              </div>
            </section>

            {mode === "research" && <ResearchPanel onNotice={notice} onSpeak={voice.speak} />}

            {link && (
              <article>
                <p role="status">{copy.demoPreview}</p>
                {copy.shareLinkPrompt}{" "}
                <p>{decodeURIComponent(link)}</p>
                <a
                  href={link}
                  target="_blank"
                  rel="noreferrer"
                  onClick={() => preview("")}
                >
                  {copy.openInNewTab}
                </a>
                <button onClick={cancel}>{copy.cancel}</button>
              </article>
            )}

            <label>
              {copy.actionDevice}
              <select aria-label={copy.actionDevice} value={actionDevice} onChange={(e) => { actionDeviceRef.current = e.target.value; setActionDevice(e.target.value); }}>
                <option value="desktop">{copy.actionDeviceDesktop}</option>
                {(pairedDevices || []).filter((device) => !device.revoked).map((device) => (
                  <option key={device.device_id} value={device.device_id}>{device.device_name}</option>
                ))}
              </select>
            </label>
            <div className="row">
              <button type="button" onClick={() => setTranslateOpen((open) => !open)}>{copy.translateAction}</button>
            </div>
            {translateOpen && (
              <form
                className="row"
                onSubmit={(event) => {
                  event.preventDefault();
                  const source = input.trim();
                  if (!source) return;
                  translationSource.current = source;
                  submit(`Translate to ${translateTarget} and keep names, numbers, links, quoted spellings, and technical terms unchanged:\n${source}`, "ask");
                }}
              >
                <label>
                  {copy.translateTarget}
                  <select aria-label={copy.translateTarget} value={translateTarget} onChange={(e) => setTranslateTarget(e.target.value)}>
                    <option>Hindi</option>
                    <option>Spanish</option>
                    <option>French</option>
                    <option>Arabic</option>
                  </select>
                </label>
                <button type="submit">{copy.translateSend}</button>
              </form>
            )}
            <p className="vayu-muted" role="status">{copy.suggestionsFollow}</p>
            {ideas.some(([name]) => !ideaReason(name) && (settings.favoriteExamples.length === 0 || settings.favoriteExamples.includes(name))) && (
              <section aria-label={copy.suggestedNext}>
                <small>{copy.suggestedNext}</small>
                <div className="row">
                  {ideas.filter(([name]) => !ideaReason(name) && (settings.favoriteExamples.length === 0 || settings.favoriteExamples.includes(name))).map(([name, text]) => (
                    <button
                      key={`next-${name}`}
                      type="button"
                      aria-label={`${copy.suggestedNext}: ${copy[name]}`}
                      onClick={() => {
                        setInput(text);
                        field.current?.focus();
                      }}
                    >
                      {copy[name]}
                    </button>
                  ))}
                </div>
              </section>
            )}

            <div className="ideas">
              {ideas.map(([name, text, Icon]) => {
                const reason = ideaReason(name);
                const category =
                  name === "ideaNote"
                    ? copy.exampleCategoryNotes
                    : name === "ideaEvent"
                      ? copy.exampleCategoryCalendar
                      : name === "ideaRemind"
                        ? copy.exampleCategoryReminders
                        : copy.exampleCategorySearch;
                return (
                <button
                  key={name}
                  aria-label={copy[name]}
                  disabled={busy || !!reason}
                  title={reason || undefined}
                  aria-disabled={reason ? true : undefined}
                  onClick={() => {
                    voice.stop();
                    preview("");
                    setInput(text);
                    field.current?.focus();
                  }}
                >
                  <Icon aria-hidden="true" />
                  {copy[name]}
                  <small>{category}</small>
                </button>
                );
              })}
            </div>
            {ideas.some(([name]) => ideaReason(name)) && (
              <small role="status">
                {ideas
                  .map(([name]) => {
                    const reason = ideaReason(name);
                    return reason ? fillCopy(copy.suggestionUnavailable, { name: copy[name], reason }) : "";
                  })
                  .filter(Boolean)
                  .join(" ")}
              </small>
            )}

            {!reminderReady && (
              <p className="vayu-muted" role="status">{copy.loadingReminders}</p>
            )}
            {reminders.some((r) => r.status === "scheduled" && r.delivery !== "failed") && (
              <section className="vayu-card reminders-card">
                <h2>{copy.scheduledReminders}</h2>
                {reminders.filter((r) => r.status === "scheduled" && r.delivery !== "failed").map((r) => (
                  <div className="setting-row" key={r.reminder_id}>
                    <div>
                      <strong>{r.title}</strong>
                      <div className="vayu-muted">
                        <time dateTime={r.due_at_utc}>{reminderTime(r, settings.displayLocale)}</time>
                        {" · "}
                        {r.status}
                        {" · "}
                        {copy.reminderDelivery} {r.delivery || "pending"}
                      </div>
                      <label>
                        {copy.editReminderTime}
                        <input
                          type="datetime-local"
                          aria-label={`${copy.editReminderTime} ${r.title}`}
                          defaultValue={new Date(r.due_at_utc).toISOString().slice(0, 16)}
                        />
                      </label>
                    </div>
                    <div className="row">
                      <button type="button" disabled={busy} onClick={(event) => {
                        const field = event.currentTarget.parentElement?.parentElement?.querySelector("input");
                        const next = field instanceof HTMLInputElement ? field.value : "";
                        if (!next) return;
                        change(() => vayuApi.updateReminder(r.reminder_id, { due_at: new Date(next).toISOString() }));
                      }}>{copy.saveReminderTime}</button>
                      <button type="button" disabled={busy} onClick={() => change(() =>
                        vayuApi.updateReminder(r.reminder_id, {
                          due_at: new Date(Math.max(Date.now(), Date.parse(r.due_at_utc)) + 600000).toISOString(),
                        })
                      )}>{copy.postponeReminder}</button>
                      <button type="button" disabled={busy} onClick={() => change(() =>
                        vayuApi.updateReminder(r.reminder_id, {status: "cancelled"})
                      )}>{copy.cancelReminder}</button>
                    </div>
                  </div>
                ))}
              </section>
            )}
            {reminders.some((r) => r.status === "completed") && (
              <section className="vayu-card reminders-card">
                <h2>{copy.completedReminders}</h2>
                {reminders.filter((r) => r.status === "completed").map((r) => (
                  <div className="setting-row" key={r.reminder_id}>
                    <div>
                      <strong>{r.title}</strong>
                      <div className="vayu-muted">
                        {fillCopy(copy.reminderMeta, { when: reminderTime(r, settings.displayLocale), status: r.status, deliveryLabel: copy.reminderDelivery, delivery: r.delivery || "delivered" })}
                      </div>
                    </div>
                    <button type="button" disabled={busy} onClick={() => change(() =>
                      vayuApi.deleteReminder(r.reminder_id)
                    )}>{copy.removeReminder}</button>
                  </div>
                ))}
              </section>
            )}
            {reminders.some((r) => r.delivery === "failed" && r.status !== "completed") && (
              <section className="vayu-card reminders-card">
                <h2>{copy.failedReminders}</h2>
                {reminders.filter((r) => r.delivery === "failed" && r.status !== "completed").map((r) => (
                  <div className="setting-row" key={r.reminder_id}>
                    <div>
                      <strong>{r.title}</strong>
                      <div className="vayu-muted">
                        {fillCopy(copy.reminderMeta, { when: reminderTime(r, settings.displayLocale), status: r.status, deliveryLabel: copy.reminderDelivery, delivery: r.delivery })}
                      </div>
                    </div>
                    <button type="button" disabled={busy} onClick={() => change(() =>
                      vayuApi.deleteReminder(r.reminder_id)
                    )}>{copy.removeReminder}</button>
                  </div>
                ))}
              </section>
            )}

            <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
              <h2>{copy.conversation}</h2>
              {topics.length > 0 && (
                <label>
                  <span className="vayu-muted">{copy.openConversation}</span>
                  <select
                    aria-label={copy.openConversation}
                    value={topic}
                    onChange={(event) => {
                      const next = event.target.value;
                      selectConversation(next);
                      setTopic(next);
                    }}
                  >
                    {topics.map((id, index) => (
                      <option key={id} value={id}>{copy.conversation} {index + 1}</option>
                    ))}
                  </select>
                </label>
              )}
              {topic && (
                <small>{copy.conversationSession} {topic}</small>
              )}
              <button
                type="button"
                aria-label={copy.newTopic}
                onClick={() => {
                  const next = startConversation();
                  setTopics((old) => (old.length ? [...old, next] : [next]));
                  setTopic(next);
                  setInput("");
                  preview("");
                  retry.current = { text: "", id: "" };
                  notice(copy.freshTopicNotice);
                  field.current?.focus();
                }}
              >
                {copy.newTopic}
              </button>
              <button
                type="button"
                aria-pressed={maskPrivate}
                aria-label={
                  maskPrivate ? copy.showPrivatePreviews : copy.hidePrivatePreviews
                }
                disabled={presenting}
                onClick={() => setHidePrivate((v) => !v)}
              >
                {maskPrivate ? copy.showPrivatePreviews : copy.hidePrivatePreviews}
              </button>
              <select
                aria-label={copy.filterTasksByStatus}
                value={taskFilter}
                onChange={(e) => setTaskFilter(e.target.value as "all" | "active" | "completed")}
              >
                <option value="all">{copy.filterAllTasks}</option>
                <option value="active">{copy.filterActivePending}</option>
                <option value="completed">{copy.filterCompletedTasks}</option>
              </select>
              <select
                aria-label={copy.filterTasksByDate}
                value={dateFilter}
                onChange={(e) => setDateFilter(e.target.value as "all" | "today")}
              >
                <option value="all">{copy.filterAllDates}</option>
                <option value="today">{copy.filterToday}</option>
              </select>
              <select
                aria-label={copy.filterTasksByDevice}
                value={deviceFilter}
                onChange={(e) => setDeviceFilter(e.target.value)}
              >
                <option value="all">{copy.filterAllDevices}</option>
                {[...new Set(tasks.map((item) => item.active_device).filter(Boolean))].map((device) => (
                  <option key={device} value={device}>{device}</option>
                ))}
              </select>
              <label>
                <input
                  type="checkbox"
                  checked={showArchived}
                  onChange={(e) => setShowArchived(e.target.checked)}
                />
                {copy.showArchived}
              </label>
              <span className="grow" />
              <label>
                <Search aria-hidden="true" />
                <input
                  aria-label={copy.searchHistory}
                  placeholder={copy.searchPlaceholder}
                  value={query}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
              <button
                disabled={busy}
                aria-label={copy.clearHistory}
                onClick={() =>
                  confirm(
                    copy.clearHistoryConfirm,
                  ) && change(vayuApi.clear)
                }
              >
                <Trash2 aria-hidden="true" />
              </button>
            </div>
            <small>{[voice.timing, metric].filter(Boolean).join(" · ")}</small>
            {maskPrivate && (
              <div className="review-box" role="status">
                <strong>{copy.privatePreviewsHidden}</strong>{" "}
                {presenting
                  ? copy.presentationHistoryMasked
                  : copy.sensitiveHistoryMasked}
              </div>
            )}
            {!historyReady && (
              <p className="vayu-muted" role="status">{copy.loadingHistory}</p>
            )}
            {historyReady && !topicTasks.length && (
              <div className="empty">
                <AudioLines aria-hidden="true" />
                <b>{copy.noCommandsYet}</b>
                <p>
                  {copy.emptyHistoryHelp}
                </p>
              </div>
            )}
            {topicTasks.length > 0 && visibleTasks.length === 0 && !maskPrivate && (
              <div className="empty" role="status">
                <b>{copy.noMatchingCommands}</b>
                <p>{copy.noMatchingHelp}</p>
              </div>
            )}
            {!maskPrivate &&
              visibleTasks.map((t) => (
                <TaskCard
                  key={t.task_id}
                  task={t}
                  isLatest={t === tasks[0]}
                  busy={busy}
                  approvalStale={staleApprovals[t.task_id] === `${t.plan_version ?? ""}:${t.approval_digest ?? ""}`}
                  approvalInDialog={approvalOpen && pendingApproval?.task_id === t.task_id}
                  approvedParameters={approvedParams[t.task_id]}
                  locale={settings.displayLocale}
                  onSpeak={(text) => voice.speak(hidePrivate || presenting ? copy.privatePreviewsHidden : text)}
                  onEditDraft={(txt) => {
                    setInput(txt);
                    preview("");
                    field.current?.focus();
                  }}
                  onCorrect={(txt) => {
                    setInput(txt);
                    preview("");
                    notice(copy.taskCorrectNotice);
                    field.current?.focus();
                  }}
                  onAskInstead={(txt) => {
                    chooseMode("ask");
                    setInput(txt);
                    preview("");
                    field.current?.focus();
                  }}
                  onRetry={(txt, taskMode) => {
                    setInput(txt);
                    submit(txt, taskMode);
                  }}
                  onBranch={(txt) => {
                    setInput(txt);
                    preview("");
                    retry.current = { text: "", id: "" };
                    notice(copy.freshTopicNotice);
                    field.current?.focus();
                  }}
                  onApprove={(task) => {
                    if (staleApprovals[task.task_id] === `${task.plan_version ?? ""}:${task.approval_digest ?? ""}`) {
                      notice(copy.taskApprovalInvalidated);
                      return;
                    }
                    const snapshot = task.steps
                      .map((step) => {
                        const parameters = step.proposal?.parameters || {};
                        return Object.entries(parameters)
                          .filter(([key]) => !/(password|secret|token|credential|api[_-]?key)/i.test(key))
                          .map(([key, value]) => `${key}=${typeof value === "string" ? value : JSON.stringify(value)}`)
                          .join(", ");
                      })
                      .filter(Boolean)
                      .join(" · ");
                    setApprovedParams((old) => ({ ...old, [task.task_id]: snapshot }));
                    change(
                      () =>
                        vayuApi.confirmTask(task.task_id, true, {
                          approval_id: task.approval_id,
                          plan_version: task.plan_version,
                          approval_digest: task.approval_digest,
                        }),
                      true,
                    );
                  }}
                  onDecline={(task) =>
                    change(
                      () =>
                        vayuApi.confirmTask(task.task_id, false, {
                          approval_id: task.approval_id,
                        }),
                      true,
                    )
                  }
                  onExecutePlan={(tid) => change(() => vayuApi.executePlan(tid))}
                  onEditStepRecipient={(tid, recipient) => {
                    const current = tasks.find((item) => item.task_id === tid);
                    setStaleApprovals((old) => ({
                      ...old,
                      [tid]: `${current?.plan_version ?? ""}:${current?.approval_digest ?? ""}`,
                    }));
                    change(() => vayuApi.editTaskPlan(tid, { recipient }));
                  }}
                  onCancelTask={(tid) => change(() => vayuApi.cancelTask(tid), true)}
                  onStopTask={(tid) => stopTask(tid)}
                  onVerifyTask={(tid) => change(() => vayuApi.verifyTask(tid))}
                  onChooseWindow={(tid, window) =>
                    change(() => vayuApi.editTaskPlan(tid, { parameters: { window } }))
                  }
                  onSwapSides={(task) => change(() => swapSides(task))}
                  onUndoTask={(tid) => change(() => vayuApi.undoTask(tid))}
                  onUndo={(id) =>
                    confirm(copy.undoStepConfirm) &&
                    change(() => vayuApi.reverseAudit(id))
                  }
                  onDeleteThatNote={() => {
                    setInput("Delete that note");
                    field.current?.focus();
                  }}
                  onReuseAnswer={(text) => {
                    setInput(text);
                    field.current?.focus();
                  }}
                  feedback={feedback[t.task_id]}
                  onFeedback={(choice) => setFeedback((old) => ({ ...old, [t.task_id]: choice }))}
                  title={session ? settings.taskTitles[`${session.account_id}:${t.task_id}`] : ""}
                  pinned={!!session && settings.pinnedTasks.includes(`${session.account_id}:${t.task_id}`)}
                  archived={!!session && settings.archivedTasks.includes(`${session.account_id}:${t.task_id}`)}
                  onRename={(nextTitle) => {
                    if (!session) return;
                    const clean = nextTitle.trim().slice(0, 80);
                    if (!clean || /(password|secret|token|api[_-]?key)\s*[:=]/i.test(clean)) return;
                    const key = `${session.account_id}:${t.task_id}`;
                    updateSettings({ ...settings, taskTitles: { ...settings.taskTitles, [key]: clean } });
                  }}
                  onPin={() => {
                    if (!session) return;
                    const key = `${session.account_id}:${t.task_id}`;
                    const pinned = settings.pinnedTasks.includes(key);
                    updateSettings({ ...settings, pinnedTasks: pinned ? settings.pinnedTasks.filter((item) => item !== key) : [...settings.pinnedTasks, key] });
                  }}
                  onArchive={() => {
                    if (!session) return;
                    const key = `${session.account_id}:${t.task_id}`;
                    const archived = settings.archivedTasks.includes(key);
                    updateSettings({ ...settings, archivedTasks: archived ? settings.archivedTasks.filter((item) => item !== key) : [...settings.archivedTasks, key] });
                  }}
                  onExport={() => {
                    const blob = new Blob([`${t.normalized_input}\n${t.summary}`], { type: "text/plain" });
                    const href = URL.createObjectURL(blob);
                    const link = document.createElement("a");
                    link.href = href;
                    link.download = `${t.task_id}.txt`;
                    link.click();
                    URL.revokeObjectURL(href);
                  }}
                />
              ))}
          </>
        )}

        {tab === "live" && (
          <section className="vayu-card">
            <h1 className="page-title" style={{ marginTop: 0 }}>{copy.latestPlan}</h1>
            <p className="vayu-muted">
              {copy.allowedResearchHosts}{" "}
              {security?.allowed_research_hosts?.join(", ") || copy.noResearchHosts}
            </p>
            {maskPrivate ? (
              <p className="vayu-muted" role="status">
                {copy.privatePreviewsHidden}
              </p>
            ) : tasks[0] ? (
              <pre
                style={{
                  background: "#080b10",
                  padding: 16,
                  borderRadius: 12,
                  overflowX: "auto",
                  fontSize: 12,
                }}
              >
                {JSON.stringify(tasks[0], null, 2)}
              </pre>
            ) : (
              <p className="vayu-muted">{copy.noTaskActive}</p>
            )}
          </section>
        )}

        {tab === "audit" && (
          <section className="vayu-card">
            <h1 className="page-title" style={{ marginTop: 0 }}>{copy.activityLog}</h1>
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
                    <strong style={{ marginLeft: 8 }}>{safeAuditText(entry.summary)}</strong>
                    <div className="vayu-muted" style={{ marginTop: 4 }}>
                      {entry.action_type} · {entry.verdict} · {safeAuditText(entry.reason)} · {entry.device}
                    </div>
                  </div>
                  {entry.reversible && (
                    <button
                      className="vayu-btn"
                      onClick={async () => {
                        if (confirm(copy.undoStepConfirm))
                          change(() => vayuApi.reverseAudit(entry.entry_id));
                      }}
                    >
                      {copy.taskUndo}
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
                <h1 className="page-title" style={{ margin: 0, fontSize: 18 }}>{copy.encryptedMemoryTitle}</h1>
                <button
                  className="vayu-btn danger"
                  onClick={async () => {
                    if (confirm(copy.wipeMemoryConfirm))
                      change(vayuApi.wipeMemory);
                  }}
                >
                  {copy.wipeMemoryAction}
                </button>
              </div>
              <p className="vayu-muted">
                {fillCopy(copy.memoryCounts, {
                  preferences: memory.preferences.length,
                  contacts: memory.contacts.length,
                  projects: memory.projects.length,
                })}
                {memory.memory_enabled === false ? copy.collectionPaused : ""}
              </p>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  change(async () => {
                    const mine = signIn.current;
                    await vayuApi.preference(pref, value);
                    if (mine !== signIn.current) return;
                    key("");
                    edit("");
                  });
                }}
              >
                <input
                  required
                  aria-label={copy.preferenceName}
                  placeholder={copy.fieldName}
                  value={pref}
                  onChange={(e) => key(e.target.value)}
                />
                <input
                  required
                  aria-label={copy.preferenceValue}
                  placeholder={copy.fieldValue}
                  value={value}
                  onChange={(e) => edit(e.target.value)}
                />
                <button className="primary">{copy.save}</button>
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
                    {copy.edit}
                  </button>
                  <button
                    onClick={() =>
                      confirm(copy.deletePreferenceConfirm) &&
                      change(() => vayuApi.forget("preferences", p.key))
                    }
                  >
                    {copy.delete}
                  </button>
                </p>
              ))}
              {memory.projects.map((p) => (
                <p key={p.project_id}>
                  {p.name} · {p.summary}
                  <button
                    onClick={() =>
                      confirm(copy.deleteProjectConfirm) &&
                      change(() => vayuApi.forget("projects", p.name))
                    }
                  >
                    {copy.delete}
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
                      confirm(copy.deleteContactConfirm) &&
                      change(() => vayuApi.forget("contacts", c.contact_id))
                    }
                  >
                    {copy.delete}
                  </button>
                </div>
              ))}
            </section>

            <section className="vayu-card">
              <h2 style={{ marginTop: 0, fontSize: 16 }}>{copy.routinesTitle}</h2>
              {routines.length === 0 ? (
                <p className="vayu-muted">{copy.noRoutines}</p>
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
                      {r.status === "active" ? copy.pause : copy.resume}
                    </button>
                  </div>
                ))
              )}
            </section>
          </div>
        )}

        {tab === "security" && (
          <section className="vayu-card">
            <h1 className="page-title" style={{ marginTop: 0 }}>{copy.securityPermissionsTitle}</h1>
            <p className="vayu-muted">{copy.accountPermissionsHelp}</p>
            <p className="vayu-muted">{copy.localPermissionsHelp}</p>
            <p className="vayu-muted">{copy.permissionInventoryHelp}</p>
            <p className="vayu-muted">{fillCopy(copy.grantTaskContext, { context: tasks[0] ? `${tasks[0].normalized_input} · ${tasks[0].status}` : copy.noCommandsYet })}</p>
            <h2>{copy.permissionDataSources}</h2>
            <p className="vayu-muted">{memory.memory_enabled ? copy.enableDurableMemory : copy.memoryHelp}</p>
            <h2>{copy.permissionIntegrations}</h2>
            <ul>
              {permissions.filter((perm) => perm.permission_id === "calendar.events" || perm.permission_id === "browser.research").map((perm) => (
                <li key={perm.permission_id}>{perm.permission_id === "browser.research" ? copy.browserLinks : perm.title} · {perm.granted ? copy.granted : copy.revoked}</li>
              ))}
            </ul>
            <h2>{copy.permissionTools}</h2>
            <ul>
              {(engineTools ?? []).map((tool) => (
                <li key={tool.id}>{tool.label} · {tool.status.replaceAll("_", " ")}</li>
              ))}
            </ul>
            <h2>{copy.permissionDevices}</h2>
            <ul>
              {(pairedDevices ?? []).map((device) => (
                <li key={device.device_id}>{device.device_name} ({device.platform}) · {device.revoked ? copy.deviceRevoked : copy.deviceActive}</li>
              ))}
            </ul>
            {permissionReview && <p role="status">{permissionReview}</p>}
            <p className="vayu-muted">
              {copy.hardBlockedCategories}{" "}
              {(security?.hard_blocks_enforced ?? []).join(", ")}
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
                          ? copy.browserLinks
                          : perm.title}
                      </strong>
                      <div className="vayu-muted">
                        {perm.permission_id === "browser.research"
                          ? copy.browserLinksHelp
                          : perm.permission_id === "calendar.events"
                            ? copy.calendarEventsHelp
                            : perm.description}
                      </div>
                      <div className="vayu-muted">
                        {perm.permission_id === "voice.microphone"
                          ? copy.grantOs
                          : perm.permission_id === "desktop.control"
                            ? copy.grantDevice
                            : perm.permission_id === "calendar.events" || perm.permission_id === "browser.research"
                              ? copy.grantIntegration
                              : copy.grantBackend}
                      </div>
                      <div className="vayu-muted">{fillCopy(copy.permissionScope, { scope: perm.scope || "account" })}</div>
                      <div className="vayu-muted">
                        {perm.permission_id === "voice.microphone"
                          ? copy.allowMic
                          : perm.permission_id === "calendar.events"
                            ? copy.allowCalendar
                            : perm.permission_id === "browser.research"
                              ? copy.allowResearch
                              : perm.permission_id === "desktop.control"
                                ? copy.allowPc
                                : perm.description || copy.allowUnknown}
                      </div>
                      <div className="vayu-muted">
                        {perm.permission_id === "calendar.events" || perm.permission_id === "desktop.control" ? copy.permissionWrites : copy.permissionNoWrites}
                        {" · "}
                        {perm.permission_id === "browser.research" ? copy.permissionExternal : copy.permissionNoExternal}
                      </div>
                      <button
                        type="button"
                        onClick={() => setPermissionReview(fillCopy(copy.permissionReviewing, {
                          title: perm.permission_id === "browser.research" ? copy.browserLinks : perm.title,
                          scope: perm.scope || "account",
                        }))}
                      >
                        {fillCopy(copy.permissionReview, { title: perm.permission_id === "browser.research" ? copy.browserLinks : perm.title })}
                      </button>
                    </div>
                    <button
                      className={`vayu-btn ${perm.granted ? "safe" : ""}`}
                      onClick={async () => {
                        const next = !perm.granted;
                        const title = perm.permission_id === "browser.research" ? copy.browserLinks : perm.title;
                        if (next && !confirm(fillCopy(copy.permissionGrantConfirm, { title }))) return;
                        change(() =>
                          vayuApi.updatePermission(
                            perm.permission_id,
                            next,
                          ),
                        );
                      }}
                    >
                      {perm.granted ? copy.granted : copy.revoked}
                    </button>
                  </div>
                ))}
            </div>
          </section>
        )}

        {tab === "security" && native && !pcControl.status && (
          <p className="vayu-muted" role="status">{copy.pcStatusUnavailable}</p>
        )}
        {tab === "security" && native && pcControl.status && (
          <PcControlCard
            copy={copy}
            status={pcControl.status}
            granted={granted("desktop.control")}
            onStatus={pcControl.setStatus}
            onNotice={notice}
          />
        )}

        {tab === "settings" && (
          <SettingsCenter
            settings={settings}
            onUpdate={updateSettings}
            speechLang={voice.lang}
            engineLanguages={engineLanguages}
            pcStatus={pcControl.status}
            onSpeechLangChange={voice.setLang}
            devices={voice.devices}
            voices={voice.voices}
            micLevel={voice.level}
            micActive={voice.micActive}
            onTestMic={() => void voice.testMicrophone()}
            onSampleCommand={() => {
              setInput("List events");
              navigate("command");
              window.setTimeout(() => field.current?.focus(), 0);
            }}
            onRefreshDevices={() => void voice.refreshDevices()}
            onSpeakSample={(text) => {
              ttsStarted.current = performance.now();
              voice.speak(text);
            }}
            sessionLatency={sessionLatency}
            speechPartialMs={voice.partialMs}
            speechFinalMs={voice.finalMs}
            onRevisitOnboarding={() => {
              updateSettings({ ...settings, onboardingCompleted: false });
              setTab("command");
            }}
            onNotice={notice}
            onLeave={() => navigate("command")}
            onWipeMemory={() => {
              if (
                confirm(copy.wipeMemoryConfirm)
              ) {
                change(vayuApi.wipeMemory);
              }
            }}
            onClearHistory={() => {
              if (
                confirm(copy.clearHistoryConfirm)
              ) {
                change(vayuApi.clear);
              }
            }}
            memoryEnabled={memory.memory_enabled !== false}
            onToggleMemoryEnabled={(enabled) =>
              change(() => vayuApi.setMemoryEnabled(enabled))
            }
            session={session}
            onSessionRefresh={refreshSession}
          />
        )}
      </main>

      {pendingApproval && (
        <button type="button" onClick={() => setApprovalOpen(true)}>
          {copy.reviewApproval}
        </button>
      )}
      <ApprovalDialog
        task={pendingApproval ?? null}
        open={approvalOpen && Boolean(pendingApproval)}
        busy={busy}
        approveDisabled={
          Boolean(pendingApproval) && (
            !pendingApproval?.approval_id ||
            !pendingApproval?.approval_digest ||
            Boolean(pendingApproval?.approval_expires_at && Date.parse(pendingApproval.approval_expires_at) <= Date.now()) ||
            Boolean(pendingApproval?.steps.some((step) => Array.isArray(step.proposal?.parameters?.ambiguous_contacts) && step.proposal.parameters.ambiguous_contacts.length > 0)) ||
            (pendingApproval != null && staleApprovals[pendingApproval.task_id] === `${pendingApproval.plan_version ?? ""}:${pendingApproval.approval_digest ?? ""}`)
          )
        }
        locale={settings.displayLocale}
        onClose={() => setApprovalOpen(false)}
        onApprove={(task) => {
          if (staleApprovals[task.task_id] === `${task.plan_version ?? ""}:${task.approval_digest ?? ""}`) {
            notice(copy.taskApprovalInvalidated);
            return;
          }
          const snapshot = task.steps
            .map((step) => {
              const parameters = step.proposal?.parameters || {};
              return Object.entries(parameters)
                .filter(([key]) => !/(password|secret|token|credential|api[_-]?key)/i.test(key))
                .map(([key, value]) => `${key}=${typeof value === "string" ? value : JSON.stringify(value)}`)
                .join(", ");
            })
            .filter(Boolean)
            .join(" · ");
          setApprovedParams((old) => ({ ...old, [task.task_id]: snapshot }));
          setApprovalOpen(false);
          change(
            () =>
              vayuApi.confirmTask(task.task_id, true, {
                approval_id: task.approval_id,
                plan_version: task.plan_version,
                approval_digest: task.approval_digest,
              }),
            true,
          );
        }}
        onDecline={(task) => {
          setApprovalOpen(false);
          change(
            () =>
              vayuApi.confirmTask(task.task_id, false, {
                approval_id: task.approval_id,
              }),
            true,
          );
        }}
      />
      <CommandPalette
        open={paletteOpen}
        locale={settings.displayLocale}
        onClose={() => setPaletteOpen(false)}
        actions={
          [
            { id: "mode-ask", label: copy.paletteAskMode, category: copy.paletteCategoryMode, disabled: !!modeReason("ask"), disabledReason: modeReason("ask") || copy.paletteUnavailable, run: () => { setTab("command"); chooseMode("ask"); } },
            { id: "mode-plan", label: copy.palettePlanMode, category: copy.paletteCategoryMode, disabled: !!modeReason("plan"), disabledReason: modeReason("plan") || copy.paletteUnavailable, run: () => { setTab("command"); chooseMode("plan"); } },
            { id: "mode-agent", label: copy.paletteAgentMode, category: copy.paletteCategoryMode, disabled: !!modeReason("agent"), disabledReason: modeReason("agent") || copy.paletteUnavailable, run: () => { setTab("command"); chooseMode("agent"); } },
            { id: "mode-research", label: copy.paletteResearchMode, category: copy.paletteCategoryMode, disabled: !!modeReason("research"), disabledReason: modeReason("research") || copy.paletteUnavailable, run: () => { setTab("command"); chooseMode("research"); } },
            { id: "nav-command", label: copy.paletteGoAssistant, category: copy.paletteCategoryTab, shortcut: "Ctrl+K", run: () => navigate("command") },
            { id: "nav-live", label: copy.paletteGoInspector, category: copy.paletteCategoryTab, run: () => navigate("live") },
            { id: "nav-audit", label: copy.paletteGoActivity, category: copy.paletteCategoryTab, run: () => navigate("audit") },
            { id: "nav-memory", label: copy.paletteGoMemory, category: copy.paletteCategoryTab, run: () => navigate("memory") },
            { id: "nav-security", label: copy.paletteGoPermissions, category: copy.paletteCategoryTab, run: () => navigate("security") },
            { id: "nav-settings", label: copy.paletteGoSettings, category: copy.paletteCategoryTab, run: () => navigate("settings") },
            { id: "new-topic", label: copy.paletteNewTopic, category: copy.paletteCategoryWorkspace, run: () => { setTab("command"); setInput(""); preview(""); retry.current = { text: "", id: "" }; notice(copy.freshTopicNotice); } },
            { id: "stop-work", label: copy.paletteStopWork, category: copy.paletteCategoryWorkspace, shortcut: "Esc", disabled: !(busy || focus.kind === "running" || voice.phase === "Listening" || voice.micActive), disabledReason: copy.paletteUnavailable, run: () => { if (voice.phase === "Listening" || voice.micActive) cancel(); else stopTask(); } },
            { id: "toggle-orb", label: (native ? pcControl.status?.orb_visible : settings.orbEnabled) ? copy.hideFloatingOrb : copy.showFloatingOrb, category: copy.paletteCategoryView, shortcut: "Ctrl+Shift+V", run: toggleOrb },
            { id: "toggle-theme", label: dark ? copy.paletteLightTheme : copy.paletteDarkTheme, category: copy.paletteCategoryView, run: () => updateSettings({ ...settings, theme: dark ? "light" : "dark" }) },
            { id: "native-launch", label: copy.paletteOpenApp, category: copy.paletteCategoryNative, disabled: !!pcUnavailable || ((deviceFilter !== "all" ? deviceFilter : tasks[0]?.active_device || "all") !== "all" && (deviceFilter !== "all" ? deviceFilter : tasks[0]?.active_device || "all") !== "desktop"), disabledReason: ((deviceFilter !== "all" ? deviceFilter : tasks[0]?.active_device || "all") !== "all" && (deviceFilter !== "all" ? deviceFilter : tasks[0]?.active_device || "all") !== "desktop") ? copy.paletteDeviceScope : pcUnavailable, run: () => { navigate("command"); setInput("Open "); window.setTimeout(() => field.current?.focus(), 60); } },
            ...ideas.flatMap(([name, text]) => {
              const favorite = settings.favoriteExamples.includes(name);
              return [
                { id: `example-${name}`, label: copy[name], category: favorite ? copy.paletteFavorite : copy.paletteHarmless, disabled: !!ideaReason(name), disabledReason: ideaReason(name) || copy.paletteUnavailable, run: () => { setTab("command"); setInput(text); window.setTimeout(() => field.current?.focus(), 60); } },
                { id: `favorite-${name}`, label: `${favorite ? copy.paletteUnfavorite : copy.paletteFavorite} ${copy[name]}`, category: copy.paletteHarmless, run: () => updateSettings({ ...settings, favoriteExamples: favorite ? settings.favoriteExamples.filter((item) => item !== name) : [...settings.favoriteExamples, name] }) },
              ];
            }),
          ] as PaletteAction[]
        }
      />

      {settings.orbEnabled && !native && (
        <FloatingOrb
          state={orbState}
          level={voice.level}
          mode={mode}
          onModeChange={chooseMode}
          draft={input}
          onDraftChange={(v) => {
            voice.stop();
            setInput(v);
            preview("");
          }}
          onSubmit={() => submit()}
          onSeen={() => setHistory(acknowledged)}
          onDictate={startDictation}
          onStop={() => {
            if (voice.phase === "Listening" || voice.micActive || voice.phase === "Testing mic")
              voice.stop();
            else stopTask();
          }}
          onMuteToggle={() =>
            updateSettings({ ...settings, micMuted: !settings.micMuted })
          }
          muted={settings.micMuted}
          locale={settings.displayLocale}
          onHide={() => updateSettings({ ...settings, orbEnabled: false })}
          position={settings.orbPosition}
          snapEdge={settings.orbSnapEdge}
          onPlacementChange={(position, snapEdge) =>
            setSettings((prev) => {
              const next = { ...prev, orbPosition: position, orbSnapEdge: snapEdge };
              saveSettings(next);
              return next;
            })
          }
          reducedMotion={settings.reducedMotion || systemReducedMotion || batterySaving}
          busy={busy}
          micActive={voice.micActive}
          noticeText={message}
        />
      )}
    </div>
  );
}
