import { useEffect, useRef, useState } from "react";
import {
  Accessibility,
  Cpu,
  Download,
  Eye,
  Info,
  KeyRound,
  Mic,
  RefreshCw,
  Shield,
  Sliders,
  Sparkles,
  Trash2,
  Wrench,
} from "lucide-react";
import type {
  CapabilityTable,
  DiagnosticsSnapshot,
  PairedDevice,
  ModelSpec,
  ProviderCheckResult,
  ProviderStatus,
  SessionMe,
} from "../types";
import { pc, type PcStatus } from "../native";
import { SPEECH_LANGUAGES, engineSpeechCode, englishPackInUse, removeEnglishPack, speechRuntime, type AudioDeviceOption } from "../voice";
import { speechPackSummary } from "../speechManifest";
import { downloadOfficialPack, hasVerifiedPack, restorePreviousPack } from "../speechPack";
import {
  exportLocalPreferences,
  resetAppearanceOnly,
  resetVoiceOnly,
  defaultSettings,
  snapFloatingOrbPosition,
  type AgentMode,
  type DensityChoice,
  type OrbSnapEdge,
  type TextScaleChoice,
  type ThemeChoice,
  type VayuSettings,
} from "../settings";
import { LOCALES, fillCopy, formatDisplayDateTime, formatDisplayNumber, formatDisplayTime, type Copy, type DisplayLocale } from "../i18n";
import { vayuApi } from "../api/client";
import { PhoneLink } from "./PhoneLink";
import { OwnerAdminPanel } from "./OwnerAdminPanel";

type Section =
  | "general"
  | "voice"
  | "appearance"
  | "floating"
  | "ai"
  | "owner"
  | "tools"
  | "privacy"
  | "accessibility"
  | "about";

const BASE_SECTIONS: Array<[Section, keyof Copy, typeof Sliders, string]> = [
  ["general", "settingsGeneral", Sliders, "language locale rtl mode onboarding reset general"],
  ["voice", "settingsVoice", Mic, "microphone input output speech rate tts vosk mute voice"],
  ["appearance", "settingsAppearance", Eye, "theme dark light density font size text scale contrast motion appearance"],
  ["floating", "settingsFloating", Sparkles, "orb position top overlay snap left right edge floating assistant"],
  ["ai", "settingsAi", Cpu, "provider model latency cooldown ai"],
  ["tools", "settingsTools", Wrench, "pairing challenge revoke capabilities tools devices"],
  ["privacy", "settingsPrivacy", Shield, "memory export wipe history notifications telemetry privacy"],
  ["accessibility", "settingsAccessibility", Accessibility, "keyboard shortcuts contrast motion text scale density theme accessibility"],
  ["about", "settingsAbout", Info, "version diagnostics health request about"],
];

const SECTION_FIELDS: Record<Section, Array<keyof Copy>> = {
  general: ["displayLanguage", "defaultAgentMode", "defaultMode"],
  voice: ["speechLanguage", "microphoneInput", "outputDevice", "microphoneTest"],
  appearance: ["theme", "density", "textScale", "highContrast"],
  floating: ["alwaysOnTop"],
  ai: ["activeProvider"],
  tools: ["capabilityInventory", "pairedDevices"],
  privacy: ["enableDurableMemory"],
  accessibility: ["highContrast", "theme", "density", "textScale"],
  about: [],
  owner: [],
};

function sectionSearchText(copy: Copy, key: keyof Copy, keywords: string, fields: Array<keyof Copy>) {
  return [sectionLabel(copy, key), keywords, ...fields.map((field) => String(copy[field]))]
    .join(" ")
    .toLowerCase();
}

function looksLikeSecret(query: string) {
  return query.length >= 24 && !/\s/.test(query);
}

function hideProviderText(text: string) {
  return text
    .replace(/\b(password|secret|token|credential|api[_-]?key)\b(\s*[:=]\s*|\s+)\S+/gi, "$1 [hidden]")
    .replace(/\bBearer\s+\S+/gi, "Bearer [hidden]")
    .replace(/\bsk-[A-Za-z0-9_-]+/g, "[hidden]");
}

function ownDevices(devices: PairedDevice[], account?: string) {
  if (!Array.isArray(devices)) return [];
  if (!account) return devices;
  return devices.filter((device) => !device.account_id || device.account_id === account);
}

function hideDiagnosticText(text: string) {
  return hideProviderText(text)
    .replace(/[A-Za-z]:\\[^\s]+/g, "[hidden path]")
    .replace(/(?:\/(?:Users|home|var|tmp)\/)[^\s]+/g, "[hidden path]")
    .replace(/\b(?:speaker|voice)[_-]?id\s*[:=]\s*\S+/gi, "speaker [hidden]")
    .replace(/\btranscript\s*[:=]\s*.+$/gi, "transcript [hidden]");
}

function sectionLabel(copy: Copy, key: keyof Copy) {
  return String(copy[key]);
}

interface Props {
  settings: VayuSettings;
  onUpdate: (next: VayuSettings) => void;
  speechLang: string;
  engineLanguages: string[];
  pcStatus: PcStatus | null;
  onSpeechLangChange: (lang: string) => void;
  devices: AudioDeviceOption[];
  voices: SpeechSynthesisVoice[];
  micLevel: number;
  micActive: boolean;
  onTestMic: () => void;
  onSampleCommand: () => void;
  onRefreshDevices: () => void;
  onSpeakSample: (text: string) => void;
  onRevisitOnboarding: () => void;
  onNotice: (msg: string) => void;
  onWipeMemory: () => void;
  onClearHistory: () => void;
  memoryEnabled: boolean;
  onToggleMemoryEnabled: (enabled: boolean) => void;
  session?: SessionMe | null;
  onSessionRefresh?: () => Promise<void>;
  onLeave: () => void;
  speechPartialMs: number | null;
  speechFinalMs: number | null;
  sessionLatency?: {
    ui: number[];
    phase: number[];
    speech: number[];
    tts: number[];
    tool: number[];
    partial: number[];
    final: number[];
    windowMs: number | null;
  };
}

function percentile(values: number[], point: number) {
  if (!values.length) return "—";
  const sorted = [...values].sort((a, b) => a - b);
  const index = Math.min(sorted.length - 1, Math.max(0, Math.ceil((point / 100) * sorted.length) - 1));
  return sorted[index];
}

export function SettingsCenter({
  settings,
  onUpdate,
  speechLang,
  engineLanguages,
  pcStatus,
  onSpeechLangChange,
  devices,
  voices,
  micLevel,
  micActive,
  onTestMic,
  onSampleCommand,
  onRefreshDevices,
  onSpeakSample,
  onRevisitOnboarding,
  onNotice,
  onWipeMemory,
  onClearHistory,
  memoryEnabled,
  onToggleMemoryEnabled,
  session = null,
  onSessionRefresh,
  onLeave,
  sessionLatency,
  speechPartialMs,
  speechFinalMs,
}: Props) {
  const copy = LOCALES[settings.displayLocale] || LOCALES.en;
  const [section, setSection] = useState<Section>("general");
  const [speechPackState, setSpeechPackState] = useState<"ready" | "absent" | "failed">("absent");
  const [navSearch, setNavSearch] = useState("");
  const navRef = useRef<HTMLElement>(null);
  const [providers, setProviders] = useState<ProviderStatus | null>(null);
  const [models, setModels] = useState<ModelSpec[]>([]);
  const [modelRead, setModelRead] = useState<"pending" | "ready" | "failed">("pending");
  const [checkResult, setCheckResult] = useState<ProviderCheckResult | null>(null);
  const [pairedDevices, setPairedDevices] = useState<PairedDevice[]>([]);
  const [challenge, setChallenge] = useState<{ code: string; account_id: string; expires_at: string } | null>(null);
  useEffect(() => {
    if (section !== "voice") return;
    void hasVerifiedPack().then((ready) => setSpeechPackState(ready ? "ready" : "absent")).catch(() => setSpeechPackState("failed"));
  }, [section]);
  useEffect(() => {
    if (!challenge) return;
    if (section !== "tools" || document.hidden) {
      setChallenge(null);
      return;
    }
    const hide = () => setChallenge(null);
    const remaining = Date.parse(challenge.expires_at) - Date.now();
    const timer = window.setTimeout(hide, Math.min(120000, Math.max(0, remaining)));
    document.addEventListener("visibilitychange", hide);
    return () => {
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", hide);
    };
  }, [challenge, section]);
  const [capabilities, setCapabilities] = useState<CapabilityTable | null>(null);
  const [capabilityRead, setCapabilityRead] = useState<"pending" | "ready" | "failed">("pending");
  const [providerRead, setProviderRead] = useState<"pending" | "ready" | "failed">("pending");
  const [diagnostics, setDiagnostics] = useState<DiagnosticsSnapshot | null>(null);
  const [deviceRead, setDeviceRead] = useState<"pending" | "ready" | "failed">("pending");
  const [diagnosticsRead, setDiagnosticsRead] = useState<"pending" | "ready" | "failed">("pending");

  const allSections: Array<[Section, keyof Copy, typeof Sliders, string]> =
    session?.role === "owner"
      ? [
          ...BASE_SECTIONS.slice(0, 5),
          ["owner", "settingsOwner", KeyRound, "api key secret credential vault catalog budget audit owner"],
          ...BASE_SECTIONS.slice(5),
        ]
      : BASE_SECTIONS;

  const q = navSearch.trim().toLowerCase();
  const visibleSections = q && !looksLikeSecret(q)
    ? allSections.filter(([id, key, , kw]) => sectionSearchText(copy, key, kw, SECTION_FIELDS[id]).includes(q))
    : q
      ? []
      : allSections;
  const matchedSection = !q || looksLikeSecret(q)
    ? ""
    : (visibleSections.find(([id]) =>
      SECTION_FIELDS[id].some((field) => String(copy[field]).toLowerCase().includes(q)),
    ) || visibleSections[0] || ["", "", null, ""])[0];
  useEffect(() => {
    if (!matchedSection) return;
    setSection(matchedSection as Section);
  }, [matchedSection]);

  useEffect(() => {
    if (section === "ai") {
      setProviders(null);
      setProviderRead("pending");
      vayuApi.getProviders().then((status) => {
        setProviders(status);
        setProviderRead("ready");
      }).catch(() => {
        setProviders(null);
        setProviderRead("failed");
      });
      setModels([]);
      setModelRead("pending");
      vayuApi.listModels().then((rows) => {
        setModels(Array.isArray(rows) ? rows : []);
        setModelRead("ready");
      }).catch(() => {
        setModels([]);
        setModelRead("failed");
      });
    } else if (section === "tools") {
      setDeviceRead("pending");
      vayuApi.listDevices().then((devices) => {
        setPairedDevices(ownDevices(devices, session?.account_id));
        setDeviceRead("ready");
      }).catch(() => {
        setDeviceRead("failed");
      });
      setCapabilities(null);
      setCapabilityRead("pending");
      vayuApi.getCapabilities().then((table) => {
        setCapabilities(table);
        setCapabilityRead("ready");
      }).catch(() => {
        setCapabilities(null);
        setCapabilityRead("failed");
      });
    } else if (section === "about") {
      setDiagnostics(null);
      setDiagnosticsRead("pending");
      vayuApi.getDiagnostics().then((snapshot) => {
        setDiagnostics(snapshot);
        setDiagnosticsRead("ready");
      }).catch(() => {
        setDiagnostics(null);
        setDiagnosticsRead("failed");
      });
    }
  }, [section, session?.account_id]);

  const audioInputs = devices.filter((d) => d.kind === "audioinput");
  const audioOutputs = devices.filter((d) => d.kind === "audiooutput");

  const set = <K extends keyof VayuSettings>(k: K, v: VayuSettings[K]) =>
    onUpdate({ ...settings, [k]: v });

  const moveSection = (delta: number) => {
    const buttons = [...(navRef.current?.querySelectorAll<HTMLButtonElement>("button") ?? [])];
    if (!buttons.length) return;
    const focused = buttons.findIndex((button) => button === document.activeElement);
    const current =
      focused >= 0
        ? focused
        : Math.max(
            0,
            buttons.findIndex((button) => button.getAttribute("aria-current") === "true"),
          );
    const next = (current + delta + buttons.length) % buttons.length;
    buttons[next]?.focus();
    buttons[next]?.click();
  };

  const native = (change: Promise<void>) => void change.catch((e) => onNotice(String(e)));

  async function handleExport() {
    try {
      const data = await vayuApi.exportMemory();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "vayu-personal-export.json";
      a.click();
      URL.revokeObjectURL(url);
      onNotice(copy.exportDone);
    } catch {
      onNotice(copy.exportFailed);
    }
  }

  function handlePreferenceExport() {
    const data = exportLocalPreferences(settings);
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "vayu-local-preferences.json";
    a.click();
    URL.revokeObjectURL(url);
    onNotice(copy.preferencesExported);
  }

  return (
    <div className="settings-layout">
      <nav
        ref={navRef}
        className="settings-nav"
        aria-label={copy.settingsSections}
        onKeyDown={(e) => {
          if (e.target instanceof HTMLInputElement) return;
          if (e.key === "ArrowDown" || e.key === "ArrowRight") {
            e.preventDefault();
            moveSection(1);
          } else if (e.key === "ArrowUp" || e.key === "ArrowLeft") {
            e.preventDefault();
            moveSection(-1);
          } else if (e.key === "Home") {
            e.preventDefault();
            const first = navRef.current?.querySelector<HTMLButtonElement>("button");
            first?.focus();
            first?.click();
          } else if (e.key === "End") {
            e.preventDefault();
            const buttons = navRef.current?.querySelectorAll<HTMLButtonElement>("button");
            const last = buttons?.[buttons.length - 1];
            last?.focus();
            last?.click();
          }
        }}
      >
        <input
          type="search"
          className="settings-search"
          aria-label={copy.searchSettings}
          placeholder={copy.searchSettingsPlaceholder}
          value={navSearch}
          onChange={(e) => setNavSearch(e.target.value)}
          onKeyDown={(e) => {
            if (e.key !== "Enter" || !q || looksLikeSecret(q)) return;
            const target = (matchedSection || section) as Section;
            const field = SECTION_FIELDS[target]?.find((item) => String(copy[item]).toLowerCase().includes(q));
            const label = field ? String(copy[field]) : "";
            const control = label ? document.querySelector<HTMLElement>(`[aria-label="${CSS.escape(label)}"]`) : null;
            control?.focus();
          }}
        />
        {q && visibleSections.length === 0 && (
          <p className="vayu-muted" role="status">{copy.noMatchingSettings}</p>
        )}
        {visibleSections.map(([id, key, Icon]) => (
          <button
            key={id}
            type="button"
            aria-current={section === id ? "true" : undefined}
            className={section === id ? "active" : ""}
            onClick={() => setSection(id)}
          >
            <Icon aria-hidden="true" />
            <span>{sectionLabel(copy, key)}</span>
          </button>
        ))}
      </nav>

      <section className="vayu-card settings-panel">
        <nav className="settings-path" aria-label={copy.settingsPath}>
          <button type="button" onClick={() => setSection("general")}>
            {copy.settingsTitle}
          </button>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{sectionLabel(copy, (allSections.find(([id]) => id === section) || BASE_SECTIONS[0])[1])}</span>
        </nav>
        <div className="row settings-escape">
          <button
            type="button"
            onClick={() => {
              if (section === "general") onLeave();
              else setSection("general");
            }}
          >
            {section === "general" ? copy.settingsBackToAssistant : copy.settingsBack}
          </button>
        </div>
        <h1 className="page-title" style={{ marginTop: 0, marginBottom: 8 }}>
          {copy.settingsTitle}
        </h1>
        {section === "general" && (
          <>
            <h2>{copy.settingsGeneral}</h2>
            <p className="vayu-muted">{copy.settingsDeviceLocal}</p>
            <p className="vayu-muted">{copy.presentationLocal}</p>
            <div className="setting-row">
              <div>
                <strong>{copy.displayLanguage}</strong>
                <div className="vayu-muted">
                  {copy.displayLanguageHelp} {copy.untestedDisplayLanguages}
                </div>
              </div>
              <select
                aria-label={copy.displayLanguage}
                value={settings.displayLocale}
                onChange={(e) => {
                  const loc = e.target.value as DisplayLocale;
                  onUpdate({ ...settings, displayLocale: loc, rtl: loc === "ar-XA" });
                }}
              >
                <option value="en">{copy.localeEnglish}</option>
                <option value="en-XA">{copy.localeLongStrings}</option>
                <option value="ar-XA">{copy.localeArabicRtl}</option>
                <option value="te">{copy.localeTelugu}</option>
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.rtlLayoutVisible}</strong>
                <div className="vayu-muted">{copy.rtlHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.rtlLayout}
                checked={settings.rtl}
                onChange={(e) => set("rtl", e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.defaultAgentMode}</strong>
                <div className="vayu-muted">{copy.defaultModeHelp}</div>
              </div>
              <select
                aria-label={copy.defaultMode}
                value={settings.defaultMode}
                onChange={(e) => set("defaultMode", e.target.value as AgentMode)}
              >
                <option value="ask">{copy.modeAsk}</option>
                <option value="plan">{copy.modePlan}</option>
                <option value="agent">{copy.modeAgent}</option>
                <option value="research">{copy.modeResearch}</option>
              </select>
            </div>
            <div className="row setting-actions">
              <button type="button" onClick={onRevisitOnboarding}>
                {copy.revisitOnboarding}
              </button>
              <p className="vayu-muted">{copy.resetLocalEffects}</p>
              <button
                type="button"
                onClick={() => {
                  if (confirm(copy.resetLocalConfirm)) {
                    onUpdate(defaultSettings());
                    onNotice(copy.localPreferencesReset);
                  }
                }}
              >
                {copy.resetLocalPreferences}
              </button>
            </div>
          </>
        )}

        {section === "voice" && (
          <>
            <h2>{copy.settingsVoice}</h2>
            <p className="vayu-muted">
              {copy.processingLabel}{" "}
              <strong>
                {engineLanguages.includes(engineSpeechCode(speechLang))
                  ? copy.processingEngine
                  : engineLanguages.length > 0
                    ? copy.processingModelMissing
                    : (speechLang === "quick" || speechLang === "en-US") && !speechRuntime().wasm
                      ? copy.processingWasmMissing
                      : (speechLang === "quick" || speechLang === "en-US") && !speechRuntime().simd
                      ? copy.processingSimdMissing
                      : speechLang === "quick" || speechLang === "en-US"
                        ? copy.processingVosk
                        : copy.processingBrowser}
              </strong>
            </p>
            <p className="vayu-muted">{copy.offlineSpeechLimit}</p>
            <p className="vayu-muted" role="status">{copy.lastUsedSpeechLanguage}: {speechLang}</p>
            <p className="vayu-muted" role="status">{copy.engineSpeechPacks}: {engineLanguages.length ? engineLanguages.join(", ") : copy.engineSpeechPacksUnknown}</p>
            <p className="vayu-muted" role="status">{copy.speechRuntime}: {speechRuntime().wasm ? copy.speechRuntimeWasm : copy.speechRuntimeNoWasm} · {speechRuntime().simd ? copy.speechRuntimeSimd : copy.speechRuntimeNoSimd}</p>
            <p className="vayu-muted" role="status">{copy.speechIsolation}</p>
            <p className="vayu-muted" role="status">{copy.speechPackPin}: {speechPackSummary()}</p>
            <p className="vayu-muted" role="status">{copy.speechPackCompatibility}</p>
            <p className="vayu-muted" role="status">{speechPackState === "ready" ? copy.speechPackReady : speechPackState === "failed" ? copy.speechPackFailed : copy.speechPackAbsent}</p>
            <button
              type="button"
              onClick={() => {
                if (!confirm(copy.speechPackConsent)) return;
                const cancel = new AbortController();
                void downloadOfficialPack(cancel.signal)
                  .then(() => setSpeechPackState("ready"))
                  .catch((error: unknown) => {
                    const message = error instanceof Error ? error.message : "";
                    setSpeechPackState("failed");
                    if (message.startsWith("Speech pack needs ") || message === "Unsupported speech model format" || message === "Speech pack smoke decode failed") onNotice(message);
                  });
              }}
            >
              {copy.downloadEnglishPack}
            </button>
            <button
              type="button"
              onClick={() => {
                void restorePreviousPack()
                  .then(() => setSpeechPackState("ready"))
                  .catch(() => setSpeechPackState("failed"));
              }}
            >
              {copy.restoreEnglishPack}
            </button>
            <button
              type="button"
              onClick={() => {
                if (englishPackInUse()) {
                  onNotice(copy.removeEnglishPackBusy);
                  return;
                }
                if (!confirm(copy.removeEnglishPackConfirm)) return;
                void removeEnglishPack().then(() => onNotice(copy.removeEnglishPackDone)).catch(() => onNotice(copy.removeEnglishPackBusy));
              }}
            >
              {copy.removeEnglishPack}
            </button>
            <p className="vayu-muted">{copy.browserLocalSpeechUnavailable}</p>
            <div className="setting-row">
              <div>
                <strong>{copy.recognitionBudget}</strong>
                <div className="vayu-muted">{copy.recognitionBudgetHelp}</div>
                <div className="vayu-muted">
                  {sessionLatency?.partial.length
                    ? `${copy.firstPartialLatency} · ${copy.samplesLabel} ${sessionLatency.partial.length} · p50: ${percentile(sessionLatency.partial, 50)} ms · p95: ${percentile(sessionLatency.partial, 95)} ms`
                    : `${copy.firstPartialLatency}: ${copy.latencyNotMeasured}`}
                </div>
                <div className="vayu-muted" role="status">
                  {copy.speechTimingOnly} {speechPartialMs !== null ? `${copy.firstPartialLatency}: ${speechPartialMs} ms` : ""} {speechFinalMs !== null ? `${copy.finalTranscriptLatency}: ${speechFinalMs} ms` : ""}
                </div>
                <div className="vayu-muted">
                  {sessionLatency?.final.length
                    ? `${copy.finalTranscriptLatency} · ${copy.samplesLabel} ${sessionLatency.final.length} · p50: ${percentile(sessionLatency.final, 50)} ms · p95: ${percentile(sessionLatency.final, 95)} ms`
                    : `${copy.finalTranscriptLatency}: ${copy.latencyNotMeasured}`}
                </div>
                {(sessionLatency?.final.at(-1) ?? sessionLatency?.partial.at(-1) ?? 0) > settings.recognitionBudgetMs && (
                  <div className="vayu-muted">{copy.recognitionOverBudget}</div>
                )}
                <div className="vayu-muted">{copy.recognitionLatencyNote}</div>
              </div>
              <input
                type="number"
                min={100}
                max={30000}
                aria-label={copy.recognitionBudget}
                value={settings.recognitionBudgetMs}
                onChange={(event) => {
                  const next = Number(event.target.value);
                  if (!Number.isFinite(next)) return;
                  set("recognitionBudgetMs", Math.min(30000, Math.max(100, Math.round(next))));
                }}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.microphoneInput}</strong>
                <div className="vayu-muted">{copy.micInputHelp}</div>
              </div>
              <div className="row">
                <select
                  aria-label={copy.microphoneDevice}
                  value={settings.inputDeviceId}
                  onChange={(e) => set("inputDeviceId", e.target.value)}
                >
                  <option value="">{copy.systemDefault}</option>
                  {audioInputs.map((d) => (
                    <option key={d.deviceId} value={d.deviceId}>
                      {d.label}
                    </option>
                  ))}
                </select>
                <button type="button" aria-label={copy.refreshAudioDevices} onClick={onRefreshDevices}>
                  <RefreshCw aria-hidden="true" />
                </button>
              </div>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.outputDevice}</strong>
                <div className="vayu-muted">
                  {audioOutputs.length
                    ? copy.outputDetected
                    : copy.outputUnavailable}
                </div>
                <div className="vayu-muted">{copy.outputSpeechUsesSystem}</div>
              </div>
              <select
                aria-label={copy.outputDevice}
                disabled
                value={settings.outputDeviceId}
                onChange={(e) => set("outputDeviceId", e.target.value)}
              >
                <option value="">{copy.systemDefault}</option>
                {audioOutputs.map((d) => (
                  <option key={d.deviceId} value={d.deviceId}>
                    {d.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.microphoneTest}</strong>
                <div className="vayu-muted">{copy.micTestHelp}</div>
              </div>
              <div className="row">
                <button type="button" onClick={onTestMic}>
                  <Mic aria-hidden="true" /> {micActive ? copy.testingMic : copy.testMic}
                </button>
                <button type="button" onClick={onSampleCommand}>{copy.sampleCommand}</button>
                <div
                  className="meter-bar"
                  style={{ width: 120 }}
                  role="meter"
                  aria-label={copy.settingsMicMeter}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={Math.round(Math.min(1, micLevel) * 100)}
                >
                  <div
                    className="meter-fill"
                    style={{ width: `${Math.round(Math.min(1, micLevel) * 100)}%` }}
                  />
                </div>
              </div>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.speechRecognitionLanguage}</strong>
                <div className="vayu-muted">{copy.speechLangHelp}</div>
                <div className="vayu-muted" role="status">{copy.recognitionPath}</div>
                <div className="vayu-muted">{copy.speechStaysLocal}</div>
              </div>
              <select
                aria-label={copy.voiceLanguageSetting}
                value={speechLang}
                onChange={(e) => onSpeechLangChange(e.target.value)}
              >
                {SPEECH_LANGUAGES.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.muteMicrophonePlayback}</strong>
                <div className="vayu-muted">{copy.muteHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.muteVoice}
                checked={settings.micMuted}
                onChange={(e) => set("micMuted", e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.handsFreeMode}</strong>
                <div className="vayu-muted">
                  {copy.handsFreeHelp}
                </div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.handsFreeOptIn}
                checked={settings.voiceMode === "hands_free"}
                onChange={(e) => {
                  if (e.target.checked) {
                    if (
                      confirm(
                        copy.handsFreeConfirm,
                      )
                    ) {
                      onUpdate({
                        ...settings,
                        voiceMode: "hands_free",
                        handsFreeConsented: true,
                      });
                    }
                  } else {
                    onUpdate({ ...settings, voiceMode: "push_to_talk", handsFreeConsented: false });
                  }
                }}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.noiseSuppressionRequest}</strong>
                <div className="vayu-muted">
                  {copy.noiseHelp}
                </div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.noiseSuppression}
                checked={settings.noiseSuppression}
                onChange={(e) => set("noiseSuppression", e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.localTtsVoice}</strong>
                <div className="vayu-muted">
                  {voices.length
                    ? `${voices.length} ${copy.localVoicesAvailable}`
                    : copy.noLocalTts}
                </div>
                {settings.voiceUri && !voices.some((voice) => voice.voiceURI === settings.voiceUri) && (
                  <div className="vayu-muted" role="status">{copy.voiceUnavailable}</div>
                )}
                <div className="vayu-muted">{copy.voiceCloneRefused}</div>
              </div>
              <select
                aria-label={copy.ttsVoice}
                value={settings.voiceUri}
                disabled={!voices.length}
                onChange={(e) => set("voiceUri", e.target.value)}
              >
                <option value="">{copy.defaultLocalVoice}</option>
                {voices.map((v) => (
                  <option key={v.voiceURI} value={v.voiceURI}>
                    {v.name} ({v.lang})
                  </option>
                ))}
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.playbackSpeed} ({formatDisplayNumber(settings.voiceRate, settings.displayLocale, 2)}×)</strong>
                <div className="vayu-muted">{copy.playbackHelp}</div>
              </div>
              <input
                type="range"
                aria-label={copy.playbackSpeed}
                min="0.75"
                max="1.5"
                step="0.05"
                value={settings.voiceRate}
                onChange={(e) => set("voiceRate", Number(e.target.value))}
              />
            </div>
            <div className="row setting-actions">
              <button
                type="button"
                onClick={() => onSpeakSample(copy.playbackSample)}
              >
                {copy.testPlayback}
              </button>
              <button
                type="button"
                onClick={() => {
                  if (!confirm(copy.resetVoiceConfirm)) return;
                  onUpdate(resetVoiceOnly(settings));
                  onNotice(copy.voicePreferencesReset);
                }}
              >
                {copy.resetVoiceSettings}
              </button>
            </div>
          </>
        )}

        {section === "appearance" && (
          <>
            <h2>{copy.settingsAppearance}</h2>
            <p className="vayu-muted">{copy.appearanceDefaults}</p>
            <div className="setting-row">
              <div>
                <strong>{copy.theme}</strong>
                <div className="vayu-muted">{copy.themeHelp}</div>
              </div>
              <select
                aria-label={copy.themeMode}
                value={settings.theme}
                onChange={(e) => set("theme", e.target.value as ThemeChoice)}
              >
                <option value="system">{copy.optionSystem}</option>
                <option value="light">{copy.optionLight}</option>
                <option value="dark">{copy.optionDark}</option>
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.layoutDensity}</strong>
                <div className="vayu-muted">{copy.densityHelp}</div>
              </div>
              <select
                aria-label={copy.density}
                value={settings.density}
                onChange={(e) => set("density", e.target.value as DensityChoice)}
              >
                <option value="comfortable">{copy.optionComfortable}</option>
                <option value="compact">{copy.optionCompact}</option>
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.textScale}</strong>
                <div className="vayu-muted">{copy.textScaleHelp}</div>
              </div>
              <select
                aria-label={copy.textScale}
                value={String(settings.textScale)}
                onChange={(e) => set("textScale", Number(e.target.value) as TextScaleChoice)}
              >
                <option value="100">{copy.scale100}</option>
                <option value="115">{copy.scale115}</option>
                <option value="130">{copy.scale130}</option>
                <option value="200">{copy.scale200}</option>
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.highContrast}</strong>
                <div className="vayu-muted">{copy.highContrastHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.highContrast}
                checked={settings.highContrast}
                onChange={(e) => set("highContrast", e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.reducedMotion}</strong>
                <div className="vayu-muted">{copy.reducedMotionHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.reducedMotion}
                checked={settings.reducedMotion}
                onChange={(e) => set("reducedMotion", e.target.checked)}
              />
            </div>
            <div className="row setting-actions">
              <button
                type="button"
                onClick={() => {
                  if (!confirm(copy.resetAppearanceConfirm)) return;
                  onUpdate(resetAppearanceOnly(settings));
                  onNotice(copy.appearanceResetNotice);
                }}
              >
                {copy.resetAppearance}
              </button>
            </div>
            <AppearanceSpecimen copy={copy} />
          </>
        )}

        {section === "floating" && (
          <>
            <h2>{copy.settingsFloating}</h2>
            <div className="setting-row">
              <div>
                <strong>{copy.showFloatingVoiceOrb}</strong>
                <div className="vayu-muted">
                  {copy.floatingHelp}
                </div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.showFloatingOrb}
                checked={pcStatus ? pcStatus.orb_visible : settings.orbEnabled}
                onChange={(e) =>
                  pcStatus ? native(pc.orb(e.target.checked)) : set("orbEnabled", e.target.checked)
                }
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.snapEdge}</strong>
                <div className="vayu-muted">
                  {copy.snapHelp}
                </div>
              </div>
              <select
                aria-label={copy.orbSnapEdge}
                value={settings.orbSnapEdge}
                onChange={(e) => {
                  const edge = e.target.value === "left" ? "left" : "right";
                  onUpdate({
                    ...settings,
                    orbSnapEdge: edge as OrbSnapEdge,
                    orbPosition: snapFloatingOrbPosition(settings.orbPosition, edge),
                  });
                }}
              >
                <option value="left">{copy.optionLeft}</option>
                <option value="right">{copy.optionRight}</option>
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.alwaysOnTop}</strong>
                <div className="vayu-muted">
                  {pcStatus
                    ? copy.alwaysOnTopNative
                    : copy.alwaysOnTopBrowser}
                </div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.alwaysOnTop}
                disabled={!pcStatus}
                checked={pcStatus?.orb_on_top ?? false}
                onChange={(e) => native(pc.orbOnTop(e.target.checked))}
              />
            </div>
            <div className="row setting-actions">
              <button
                type="button"
                onClick={() => {
                  const done = () =>
                    onNotice(
                      settings.orbSnapEdge === "left"
                        ? copy.orbResetLeft
                        : copy.orbResetRight,
                    );
                  if (pcStatus) return native(pc.orbReset().then(done));
                  set("orbPosition", null);
                  done();
                }}
              >
                {copy.resetOrbPosition}
              </button>
            </div>
          </>
        )}

        {section === "ai" && (
          <>
            <h2>{copy.settingsAiHeading}</h2>
            <p className="vayu-muted">
              {copy.aiHelp}
            </p>
            {providers?.latency ? (
              <div className="provider-list">
                <div className="setting-row">
                  <div>
                    <strong>{copy.activeProvider}</strong>
                    <div className="vayu-muted">
                      {providers.active_provider} · {providers.active_model}
                    </div>
                    {providers.checked_at && (
                      <div className="vayu-muted">
                        {copy.providerChecked}{" "}
                        <time dateTime={providers.checked_at}>{formatDisplayDateTime(providers.checked_at, settings.displayLocale)}</time>
                      </div>
                    )}
                  </div>
                  <span className="badge">
                    {providers.in_cooldown
                      ? `${copy.cooldown} (${providers.cooldown_remaining_seconds}s)`
                      : copy.ready}
                  </span>
                </div>
                {(Array.isArray(providers.providers) ? providers.providers : []).map((provider) => (
                  <div className="setting-row" key={provider.id}>
                    <div>
                      <strong>{provider.label}</strong>
                      <div className="vayu-muted">
                        {provider.model} · {provider.configured ? copy.configured : copy.notConfigured} · {provider.status}
                      </div>
                    </div>
                  </div>
                ))}
                <div className="setting-row">
                  <div>
                    <strong>{copy.configuredModels}</strong>
                    <div className="vayu-muted">
                      {modelRead === "pending"
                        ? copy.loadingModels
                        : modelRead === "failed"
                          ? copy.modelsUnavailable
                          : models.filter((model) => model.available && model.configured !== false).length
                            ? models
                                .filter((model) => model.available && model.configured !== false)
                                .map((model) => {
                                  const availability = model.available ? copy.modelAvailable : copy.modelUnavailable;
                                  const validated = model.validated_at
                                    ? fillCopy(copy.lastValidated, { time: formatDisplayDateTime(model.validated_at, settings.displayLocale) })
                                    : copy.lastValidatedMissing;
                                  return `${model.label} · ${(model.capabilities || []).join(", ")} · ${availability} · ${validated}`;
                                })
                                .join(" · ")
                            : copy.noConfiguredModels}
                    </div>
                  </div>
                </div>
                <p className="vayu-muted">{copy.usageNotIncluded}</p>
                <div className="setting-row">
                  <div>
                    <strong>{copy.measuredLatency}</strong>
                    <div className="vayu-muted">
                      {copy.samplesLabel} {providers.latency.samples} · p50:{" "}
                      {providers.latency.p50_ms ?? "—"} ms · p95:{" "}
                      {providers.latency.p95_ms ?? "—"} ms
                    </div>
                    <div className="vayu-muted">{copy.latencyConditions}</div>
                  </div>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        const res = await vayuApi.checkProvider();
                        setCheckResult({
                          ...res,
                          message: hideProviderText(res.message || ""),
                        });
                        const [status, rows] = await Promise.all([vayuApi.getProviders(), vayuApi.listModels()]);
                        setProviders(status);
                        setModels(Array.isArray(rows) ? rows : []);
                        setModelRead("ready");
                      } catch (error) {
                        setCheckResult({
                          provider: providers.active_provider,
                          model: providers.active_model,
                          ok: false,
                          status: "unavailable",
                          error_kind: "unavailable",
                          message: hideProviderText(error instanceof Error ? error.message : copy.providerStatusUnavailable),
                          latency_ms: 0,
                          attempts: 1,
                        });
                      }
                    }}
                  >
                    {copy.checkConnection}
                  </button>
                </div>
                {checkResult && (
                  <div className="review-box">
                    <strong>{copy.statusPrefix}: {checkResult.status}</strong> ({checkResult.latency_ms} ms)
                    <p className="vayu-muted">{hideProviderText(checkResult.message)}</p>
                  </div>
                )}
              </div>
            ) : (
              <p className="vayu-muted" role="status">
                {providerRead === "pending" ? copy.loadingProvider : copy.providerStatusUnavailable}
              </p>
            )}
            <div className="setting-row">
              <div>
                <strong>{copy.sessionMeasurements}</strong>
                {(
                  [
                    [copy.latencyUi, sessionLatency?.ui || []],
                    [copy.latencyFirstPhase, sessionLatency?.phase || []],
                    [copy.latencySpeech, sessionLatency?.speech || []],
                    [copy.latencyTts, sessionLatency?.tts || []],
                    [copy.latencyTool, sessionLatency?.tool || []],
                  ] as Array<[string, number[]]>
                ).map(([label, samples]) => (
                  <div className="vayu-muted" key={label}>
                    {samples.length
                      ? `${label}: ${samples[samples.length - 1]} ms · ${copy.samplesLabel} ${samples.length} · p50: ${percentile(samples, 50)} ms · p95: ${percentile(samples, 95)} ms`
                      : `${label}: ${copy.latencyNotMeasured}`}
                  </div>
                ))}
                {sessionLatency?.windowMs != null && (
                  <div className="vayu-muted">{copy.latencyWindow} {sessionLatency.windowMs} ms</div>
                )}
                <div className="vayu-muted">{copy.latencyWorkflow}</div>
                <div className="vayu-muted">{copy.latencyNotProduction}</div>
                {Math.max(
                  sessionLatency?.ui.length || 0,
                  sessionLatency?.phase.length || 0,
                  sessionLatency?.speech.length || 0,
                  sessionLatency?.tts.length || 0,
                  sessionLatency?.tool.length || 0,
                ) < 20 && <div className="vayu-muted">{copy.latencySmallSample}</div>}
                <div className="vayu-muted">{copy.latencyStop}</div>
              </div>
            </div>
          </>
        )}

        {section === "tools" && (
          <>
            <h2>{copy.settingsToolsHeading}</h2>
            <p className="vayu-muted">{copy.localPermissionsHelp}</p>
            <div className="row setting-actions">
              <button
                type="button"
                onClick={async () => {
                  try {
                    setChallenge(await vayuApi.createChallenge(120));
                  } catch {
                    setChallenge(null);
                    onNotice(copy.challengeFailed);
                  }
                }}
              >
                {copy.createPairingChallenge}
              </button>
            </div>
            {challenge && (
              <div className="review-box">
                <p>
                  {copy.accountId} <code>{challenge.account_id}</code> · {copy.singleUseChallenge} ({copy.expiresLabel}{" "}
                  {formatDisplayTime(challenge.expires_at, settings.displayLocale)}):{" "}
                  <code className="mono">{challenge.code}</code>
                  <button type="button" onClick={() => setChallenge(null)}>{copy.hideCode}</button>
                </p>
              </div>
            )}
            <PhoneLink copy={copy} onNotice={onNotice} />
            <h3>{copy.pairedDevices}</h3>
            <p className="vayu-muted">{copy.deviceLinkHelp}</p>
            <p className="vayu-muted">{copy.deviceIdsHidden}</p>
            <p className="vayu-muted">{copy.duplicateDeviceNote}</p>
            {deviceRead === "pending" && (
              <p className="vayu-muted" role="status">{copy.loadingDevices}</p>
            )}
            {deviceRead === "failed" && (
              <p className="vayu-muted" role="status">{copy.deviceListUnavailable}</p>
            )}
            {deviceRead === "ready" && pairedDevices.length === 0 && (
              <p className="vayu-muted" role="status">{copy.noPairedDevices}</p>
            )}
            {pairedDevices.map((d) => (
              <div className="setting-row" key={d.device_id}>
                <div>
                  <strong>
                    {d.device_name} ({d.platform})
                  </strong>
                  <div className="vayu-muted">
                    {!d.revoked && Date.now() - Date.parse(d.last_seen) <= 120000
                      ? copy.deviceConnected
                      : copy.deviceDisconnected}{" "}
                    · {d.revoked ? copy.deviceRevoked : copy.deviceActive} · {copy.lastSeen}{" "}
                    {formatDisplayDateTime(d.last_seen, settings.displayLocale)}
                  </div>
                </div>
                {!d.revoked && (
                  <button
                    type="button"
                    onClick={async () => {
                      if (!confirm(fillCopy(copy.deviceRevokeConfirm, { device: d.device_name }))) return;
                      await vayuApi.revokeDevice(d.device_id);
                      setPairedDevices(ownDevices(await vayuApi.listDevices(), session?.account_id));
                    }}
                  >
                    {copy.revokeDevice}
                  </button>
                )}
              </div>
            ))}
            <h3>{copy.capabilityInventory}</h3>
            {capabilityRead === "pending" && (
              <p className="vayu-muted" role="status">{copy.loadingCapabilities}</p>
            )}
            {capabilityRead === "failed" && (
              <p className="vayu-muted" role="status">{copy.capabilityUnavailable}</p>
            )}
            {capabilityRead === "ready" && (capabilities?.tools.length ?? 0) === 0 && (
              <p className="vayu-muted" role="status">{copy.noToolsListed}</p>
            )}
            {capabilities?.tools.map((t) => (
              <div className="setting-row" key={t.id}>
                <div>
                  <strong>{t.label}</strong>
                  <div className="vayu-muted">{t.reason || t.status.replaceAll("_", " ")}</div>
                </div>
                <span className="badge">
                  {t.status === "unavailable"
                    ? copy.unavailable
                    : t.granted
                      ? copy.granted
                      : copy.permissionRequired}
                </span>
              </div>
            ))}
          </>
        )}

        {section === "privacy" && (
          <>
            <h2>{copy.settingsPrivacyHeading}</h2>
            <p className="vayu-muted">
              {copy.privacyHelp}
            </p>
            <p className="vayu-muted">{copy.recordingUploadHelp}</p>
            <p className="vayu-muted">{copy.localTranscriptsStay}</p>
            <p className="vayu-muted">{copy.settingsAccountMemory}</p>
            <div className="setting-row">
              <div>
                <strong>{copy.enableDurableMemory}</strong>
                <div className="vayu-muted">
                  {copy.memoryHelp}
                </div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.enableDurableMemory}
                checked={memoryEnabled}
                onChange={(e) => onToggleMemoryEnabled(e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.telemetryOptOutVisible}</strong>
                <div className="vayu-muted">{copy.telemetryHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.telemetryOptOut}
                checked={settings.telemetryOptOut}
                onChange={(e) => set("telemetryOptOut", e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.notifyTaskUpdates}</strong>
                <div className="vayu-muted">{copy.notifyTaskUpdatesHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.notifyTaskUpdates}
                checked={settings.notifyTaskUpdates !== false}
                onChange={(e) => set("notifyTaskUpdates", e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.keepDraftsVisible}</strong>
                <div className="vayu-muted">{copy.draftsHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.keepDraftsOnError}
                checked={settings.retainDraftsOnError}
                onChange={(e) => set("retainDraftsOnError", e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.doNotDisturb}</strong>
                <div className="vayu-muted">{copy.doNotDisturbHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.doNotDisturb}
                checked={settings.doNotDisturb === true}
                onChange={(e) => set("doNotDisturb", e.target.checked)}
              />
            </div>
            {([
              ["muteCompletedNotices", copy.muteCompletedNotices],
              ["muteBlockedNotices", copy.muteBlockedNotices],
              ["muteDecisionNotices", copy.muteDecisionNotices],
              ["muteFailedNotices", copy.muteFailedNotices],
            ] as const).map(([key, label]) => (
              <div className="setting-row" key={key}>
                <div>
                  <strong>{label}</strong>
                  <div className="vayu-muted">{copy.muteNoticeHelp}</div>
                </div>
                <input
                  type="checkbox"
                  aria-label={label}
                  checked={settings[key] === true}
                  onChange={(e) => set(key, e.target.checked)}
                />
              </div>
            ))}
            <p className="vayu-muted" role="status">
              {copy.osNoticePermission}: {typeof Notification === "undefined" ? copy.osNoticeUnavailable : Notification.permission}. {copy.osNoticeHelp}
            </p>
            <div className="row setting-actions">
              <button type="button" onClick={handleExport}>
                <Download aria-hidden="true" /> {copy.exportPersonalData}
              </button>
              <button type="button" onClick={handlePreferenceExport}>
                <Download aria-hidden="true" /> {copy.exportPreferences}
              </button>
              <p className="vayu-muted" role="status">{copy.settingsScopeNote}</p>
              <button type="button" onClick={onClearHistory}>
                <Trash2 aria-hidden="true" /> {copy.clearSessionHistory}
              </button>
              <button type="button" className="danger" onClick={onWipeMemory}>
                {copy.wipeMemory}
              </button>
            </div>
          </>
        )}

        {section === "accessibility" && (
          <>
            <h2>{copy.settingsAccessibility}</h2>
            <p className="vayu-muted">
              {copy.a11yHelp}
            </p>
            <ul className="shortcut-list">
              <li>
                <kbd>Ctrl / ⌘ K</kbd> — {copy.shortcutFocusComposer}
              </li>
              <li>
                <kbd>Enter</kbd> / <kbd>Shift + Enter</kbd> — {copy.shortcutSubmit}
              </li>
              <li>
                <kbd>Escape</kbd> — {copy.shortcutEscape}
              </li>
              <li>
                <kbd>Ctrl / ⌘ Shift V</kbd> — {copy.shortcutToggleOrb}
              </li>
              <li>
                <kbd>Ctrl / ⌘ Shift P</kbd> — {copy.shortcutPalette}
              </li>
            </ul>
            <div className="setting-row">
              <div>
                <strong>{copy.theme}</strong>
                <div className="vayu-muted">{copy.a11yThemeHelp}</div>
              </div>
              <select
                aria-label={copy.accessibilityThemeMode}
                value={settings.theme}
                onChange={(e) => set("theme", e.target.value as ThemeChoice)}
              >
                <option value="system">{copy.optionSystem}</option>
                <option value="light">{copy.optionLight}</option>
                <option value="dark">{copy.optionDark}</option>
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.layoutDensity}</strong>
                <div className="vayu-muted">{copy.a11yDensityHelp}</div>
              </div>
              <select
                aria-label={copy.accessibilityDensity}
                value={settings.density}
                onChange={(e) => set("density", e.target.value as DensityChoice)}
              >
                <option value="comfortable">{copy.optionComfortable}</option>
                <option value="compact">{copy.optionCompact}</option>
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.textScale}</strong>
                <div className="vayu-muted">{copy.a11yScaleHelp}</div>
              </div>
              <select
                aria-label={copy.accessibilityTextScale}
                value={String(settings.textScale)}
                onChange={(e) => set("textScale", Number(e.target.value) as TextScaleChoice)}
              >
                <option value="100">{copy.scale100}</option>
                <option value="115">{copy.scale115}</option>
                <option value="130">{copy.scale130}</option>
                <option value="200">{copy.scale200}</option>
              </select>
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.highContrast}</strong>
                <div className="vayu-muted">{copy.a11yContrastHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.accessibilityHighContrast}
                checked={settings.highContrast}
                onChange={(e) => set("highContrast", e.target.checked)}
              />
            </div>
            <div className="setting-row">
              <div>
                <strong>{copy.reducedMotion}</strong>
                <div className="vayu-muted">{copy.a11yMotionHelp}</div>
              </div>
              <input
                type="checkbox"
                aria-label={copy.accessibilityReducedMotion}
                checked={settings.reducedMotion}
                onChange={(e) => set("reducedMotion", e.target.checked)}
              />
            </div>
            <p className="vayu-muted" role="status">{copy.switchControlsUnavailable}</p>
          </>
        )}

        {section === "owner" && session?.role === "owner" && (
          <>
            <h2>{copy.settingsOwner}</h2>
            <p className="vayu-muted">{copy.ownerDashboardHelp}</p>
            <OwnerAdminPanel
              copy={copy}
              session={session}
              locale={settings.displayLocale}
              onSessionRefresh={onSessionRefresh || (async () => {})}
              onNotice={onNotice}
            />
          </>
        )}

        {section === "about" && (
          <>
            <h2>{copy.settingsAboutHeading}</h2>
            <p className="vayu-muted">
              {copy.aboutBody}
            </p>
            <p className="vayu-muted">{copy.assetProvenance}</p>
            <p className="vayu-muted" role="status">
              {settings.telemetryOptOut ? copy.diagTelemetryOptedOut : copy.diagTelemetryLocal}
            </p>
            <p className="vayu-muted">{copy.diagnosticsRedaction}</p>
            {diagnostics ? (
              <div className="review-box mono">
                <div>{copy.diagVersion}: {hideDiagnosticText(diagnostics.version)}</div>
                <div>{copy.diagEnvironment}: {hideDiagnosticText(diagnostics.environment)}</div>
                <div>{copy.diagRequestId}: {hideDiagnosticText(diagnostics.request_id)}</div>
                <div>{copy.diagCheckpoints}: {String(diagnostics.checkpoint_ok)}</div>
                <div>{copy.diagMemoryEnabled}: {String(diagnostics.memory_enabled)}</div>
                <div>{copy.diagTasks}: {diagnostics.task_count} · {copy.diagReminders}: {diagnostics.reminder_count}</div>
                <div>{copy.diagPairedDevices}: {diagnostics.paired_device_count}</div>
                <div>{copy.secretsExposed}: {String(diagnostics.secrets_exposed)}</div>
              </div>
            ) : (
              <p className="vayu-muted" role="status">
                {diagnosticsRead === "failed" ? copy.diagnosticsUnavailable : copy.loadingDiagnostics}
              </p>
            )}
          </>
        )}
      </section>
    </div>
  );
}

function AppearanceSpecimen({ copy }: { copy: Copy }) {
  const [ran, setRan] = useState(false);
  return (
    <section className="component-specimen" aria-label={copy.componentStates}>
      <h3>{copy.componentStates}</h3>
      <div className="row">
        <button type="button" className="primary" onClick={() => setRan(true)}>
          {copy.sampleAction}
        </button>
        <button type="button" className="quiet" disabled>
          {copy.sampleDisabled}
        </button>
        <button type="button" aria-busy="true">
          {copy.sampleLoading}
        </button>
      </div>
      <input aria-label={copy.sampleField} aria-invalid="true" defaultValue="" />
      <p role="alert">{copy.sampleError}</p>
      {ran && <p role="status">{copy.sampleRan}</p>}
    </section>
  );
}
