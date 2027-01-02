import type { DisplayLocale } from "./i18n";

export type AgentMode = "ask" | "plan" | "agent" | "research";
export type ThemeChoice = "light" | "dark" | "system";
export type DensityChoice = "comfortable" | "compact";
export type TextScaleChoice = 100 | 115 | 130;
export type VoiceCaptureMode = "push_to_talk" | "hands_free";
export type OrbSnapEdge = "left" | "right";

export interface VayuSettings {
  version: 1;
  // General
  displayLocale: DisplayLocale;
  rtl: boolean;
  onboardingCompleted: boolean;
  defaultMode: AgentMode;
  // Appearance
  theme: ThemeChoice;
  density: DensityChoice;
  textScale: TextScaleChoice;
  highContrast: boolean;
  reducedMotion: boolean;
  // Floating assistant
  orbEnabled: boolean;
  orbPosition: { x: number; y: number } | null;
  orbSnapEdge: OrbSnapEdge;
  // Voice
  inputDeviceId: string;
  outputDeviceId: string;
  voiceRate: number;
  voiceUri: string;
  micMuted: boolean;
  voiceMode: VoiceCaptureMode;
  handsFreeConsented: boolean;
  noiseSuppression: boolean;
  autoSpeak: boolean;
  recognitionBudgetMs: number;
  // Privacy
  telemetryOptOut: boolean;
  retainDraftsOnError: boolean;
  privateNotifications: boolean;
  notifyTaskUpdates: boolean;
  doNotDisturb: boolean;
  muteCompletedNotices: boolean;
  muteBlockedNotices: boolean;
  muteDecisionNotices: boolean;
  muteFailedNotices: boolean;
  favoriteExamples: string[];
  taskTitles: Record<string, string>;
  pinnedTasks: string[];
  archivedTasks: string[];
}

const STORAGE_KEY = "vayu.settings.v1";

export const DEFAULT_APPEARANCE = {
  theme: "system" as ThemeChoice,
  density: "comfortable" as DensityChoice,
  textScale: 100 as TextScaleChoice,
  highContrast: false,
  reducedMotion:
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches,
};

export const DEFAULT_VOICE = {
  inputDeviceId: "",
  outputDeviceId: "",
  voiceRate: 1,
  voiceUri: "",
  micMuted: false,
  voiceMode: "push_to_talk" as VoiceCaptureMode,
  handsFreeConsented: false,
  noiseSuppression: true,
  autoSpeak: false,
  recognitionBudgetMs: 2000,
};

export function defaultSettings(): VayuSettings {
  return {
    version: 1,
    displayLocale: "en",
    rtl: false,
    onboardingCompleted: false,
    defaultMode: "agent",
    ...DEFAULT_APPEARANCE,
    orbEnabled: true,
    orbPosition: null,
    orbSnapEdge: "right",
    ...DEFAULT_VOICE,
    telemetryOptOut: true,
    retainDraftsOnError: true,
    privateNotifications: true,
    notifyTaskUpdates: true,
    doNotDisturb: false,
    muteCompletedNotices: false,
    muteBlockedNotices: false,
    muteDecisionNotices: false,
    muteFailedNotices: false,
    favoriteExamples: [],
    taskTitles: {},
    pinnedTasks: [],
    archivedTasks: [],
  };
}

export function loadSettings(): VayuSettings {
  const base = defaultSettings();
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return base;
    const parsed = JSON.parse(raw) as Partial<VayuSettings>;
    if (!parsed || typeof parsed !== "object") return base;
    return {
      ...base,
      ...parsed,
      version: 1,
      voiceRate:
        typeof parsed.voiceRate === "number"
          ? Math.min(1.5, Math.max(0.75, parsed.voiceRate))
          : base.voiceRate,
      recognitionBudgetMs:
        typeof parsed.recognitionBudgetMs === "number" && Number.isFinite(parsed.recognitionBudgetMs)
          ? Math.min(30000, Math.max(100, Math.round(parsed.recognitionBudgetMs)))
          : base.recognitionBudgetMs,
      textScale:
        parsed.textScale === 115 || parsed.textScale === 130 ? parsed.textScale : 100,
      orbSnapEdge: parsed.orbSnapEdge === "left" ? "left" : "right",
      favoriteExamples: Array.isArray(parsed.favoriteExamples)
        ? parsed.favoriteExamples.filter((item) => typeof item === "string" && /^idea(Note|Event|Remind|Search)$/.test(item))
        : base.favoriteExamples,
      taskTitles: parsed.taskTitles && typeof parsed.taskTitles === "object" ? parsed.taskTitles : base.taskTitles,
      pinnedTasks: Array.isArray(parsed.pinnedTasks) ? parsed.pinnedTasks.filter((item) => typeof item === "string") : base.pinnedTasks,
      archivedTasks: Array.isArray(parsed.archivedTasks) ? parsed.archivedTasks.filter((item) => typeof item === "string") : base.archivedTasks,
    };
  } catch {
    return base;
  }
}

export function saveSettings(next: VayuSettings): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...next, version: 1 }));
  } catch {
    // Storage unavailable (private browsing); keep in-memory state working.
  }
}

export function resetAppearanceOnly(current: VayuSettings): VayuSettings {
  return {
    ...current,
    theme: "system",
    density: "comfortable",
    textScale: 100,
    highContrast: false,
    reducedMotion:
      typeof window !== "undefined" &&
      Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches),
  };
}

export function resetVoiceOnly(current: VayuSettings): VayuSettings {
  return { ...current, ...DEFAULT_VOICE };
}

export function clampOrbPosition(
  pos: { x: number; y: number },
  size = 64,
  margin = 16,
): { x: number; y: number } {
  const maxX = Math.max(margin, window.innerWidth - size - margin);
  const maxY = Math.max(margin, window.innerHeight - size - margin);
  return {
    x: Math.min(Math.max(margin, pos.x), maxX),
    y: Math.min(Math.max(margin, pos.y), maxY),
  };
}

export function floatingOrbSize(): number {
  return window.innerWidth <= 960 ? 52 : 64;
}

export function floatingOrbTopInset(): number {
  if (window.innerWidth > 960) return 16;
  const aside = document.querySelector("aside");
  const bottom = aside?.getBoundingClientRect().bottom ?? 72;
  return Math.max(16, Math.ceil(bottom) + 8);
}

export function clampFloatingOrbPosition(pos: { x: number; y: number }): { x: number; y: number } {
  const narrow = window.innerWidth <= 960;
  const size = floatingOrbSize();
  const next = clampOrbPosition(pos, size);
  if (!narrow) return next;
  const inset = floatingOrbTopInset();
  const maxY = Math.max(inset, window.innerHeight - size - 16);
  return {
    x: next.x,
    y: Math.min(Math.max(inset, next.y), maxY),
  };
}

export function defaultFloatingOrbPosition(
  edge: OrbSnapEdge = "right",
): { x: number; y: number } {
  const size = floatingOrbSize();
  return clampFloatingOrbPosition({
    x: edge === "left" ? 16 : Math.max(16, window.innerWidth - size - 16),
    y: Math.max(16, window.innerHeight - 92),
  });
}

export function snapFloatingOrbPosition(
  pos: { x: number; y: number } | null,
  edge: OrbSnapEdge,
): { x: number; y: number } {
  const current = clampFloatingOrbPosition(pos ?? defaultFloatingOrbPosition(edge));
  const size = floatingOrbSize();
  const x = edge === "left" ? 16 : Math.max(16, window.innerWidth - size - 16);
  return clampFloatingOrbPosition({ x, y: current.y });
}

export function snapFloatingOrbAfterDrag(
  pos: { x: number; y: number },
  threshold = 80,
): { position: { x: number; y: number }; edge: OrbSnapEdge | null } {
  const current = clampFloatingOrbPosition(pos);
  const size = floatingOrbSize();
  const leftX = 16;
  const rightX = Math.max(16, window.innerWidth - size - 16);
  const distLeft = Math.abs(current.x - leftX);
  const distRight = Math.abs(current.x - rightX);
  if (distLeft > threshold && distRight > threshold) {
    return { position: current, edge: null };
  }
  const edge: OrbSnapEdge = distLeft <= distRight ? "left" : "right";
  return { position: snapFloatingOrbPosition(current, edge), edge };
}
