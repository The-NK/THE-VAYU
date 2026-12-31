import type { DisplayLocale } from "./i18n";

export type AgentMode = "ask" | "plan" | "agent" | "research";
export type ThemeChoice = "light" | "dark" | "system";
export type DensityChoice = "comfortable" | "compact";
export type TextScaleChoice = 100 | 115 | 130;
export type VoiceCaptureMode = "push_to_talk" | "hands_free";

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
  orbSnapEdge: "left" | "right";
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
  // Privacy
  telemetryOptOut: boolean;
  retainDraftsOnError: boolean;
  privateNotifications: boolean;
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
      textScale:
        parsed.textScale === 115 || parsed.textScale === 130 ? parsed.textScale : 100,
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
