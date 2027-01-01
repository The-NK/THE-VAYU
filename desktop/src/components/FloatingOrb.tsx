import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowUp,
  CheckCircle2,
  Loader2,
  Mic,
  MicOff,
  Pause,
  ShieldAlert,
  Sparkles,
  Square,
  Volume2,
  WifiOff,
  Wind,
  X,
} from "lucide-react";
import type { AgentMode } from "../types";
import {
  clampFloatingOrbPosition,
  defaultFloatingOrbPosition,
  snapFloatingOrbAfterDrag,
  snapFloatingOrbPosition,
  type OrbSnapEdge,
} from "../settings";
import { LOCALES, fillCopy, orbStateLabel, type DisplayLocale } from "../i18n";
import { sendsOnEnter } from "../session";

export type OrbState =
  | "idle"
  | "listening"
  | "transcribing"
  | "thinking"
  | "planning"
  | "awaiting_approval"
  | "executing"
  | "speaking"
  | "paused"
  | "stopped"
  | "completed"
  | "offline"
  | "error";

interface Props {
  state: OrbState;
  level: number;
  mode: AgentMode;
  onModeChange: (m: AgentMode) => void;
  draft: string;
  onDraftChange: (v: string) => void;
  onSubmit: () => void;
  onSeen: () => void;
  onDictate: () => void;
  onStop: () => void;
  onMuteToggle: () => void;
  muted: boolean;
  onHide: () => void;
  position: { x: number; y: number } | null;
  snapEdge: OrbSnapEdge;
  onPlacementChange: (position: { x: number; y: number }, snapEdge: OrbSnapEdge) => void;
  reducedMotion: boolean;
  busy: boolean;
  micActive: boolean;
  noticeText: string;
  locale: DisplayLocale;
}

export const STATE_META: Record<OrbState, { label: string; tone: string }> = {
  idle: { label: "Idle", tone: "idle" },
  listening: { label: "Listening", tone: "active" },
  transcribing: { label: "Transcribing", tone: "active" },
  thinking: { label: "Thinking", tone: "working" },
  planning: { label: "Planning", tone: "working" },
  awaiting_approval: { label: "Waiting for approval", tone: "warn" },
  executing: { label: "Applying", tone: "working" },
  speaking: { label: "Speaking", tone: "active" },
  paused: { label: "Interrupted", tone: "idle" },
  stopped: { label: "Stopped", tone: "idle" },
  completed: { label: "Completed", tone: "ok" },
  offline: { label: "Offline", tone: "error" },
  error: { label: "Failed", tone: "error" },
};

export function OrbIcon({ state }: { state: OrbState }) {
  switch (state) {
    case "listening":
    case "transcribing":
      return <Mic aria-hidden="true" />;
    case "thinking":
    case "executing":
      return <Loader2 aria-hidden="true" className="spin" />;
    case "planning":
      return <Sparkles aria-hidden="true" />;
    case "awaiting_approval":
      return <ShieldAlert aria-hidden="true" />;
    case "speaking":
      return <Volume2 aria-hidden="true" />;
    case "paused":
    case "stopped":
      return <Pause aria-hidden="true" />;
    case "completed":
      return <CheckCircle2 aria-hidden="true" />;
    case "offline":
      return <WifiOff aria-hidden="true" />;
    case "error":
      return <AlertTriangle aria-hidden="true" />;
    default:
      return <Wind aria-hidden="true" />;
  }
}

export function FloatingOrb({
  state,
  level,
  mode,
  onModeChange,
  draft,
  onDraftChange,
  onSubmit,
  onSeen,
  onDictate,
  onStop,
  onMuteToggle,
  muted,
  onHide,
  position,
  snapEdge,
  onPlacementChange,
  reducedMotion,
  busy,
  micActive,
  noticeText,
  locale,
}: Props) {
  const copy = LOCALES[locale] || LOCALES.en;
  const [expanded, expand] = useState(false);
  const setExpanded = (next: boolean) => {
    expand(next);
    if (!next) onSeen();
  };
  const dragRef = useRef<{
    dx: number;
    dy: number;
    moved: boolean;
    active: boolean;
  }>({ dx: 0, dy: 0, moved: false, active: false });
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const orbBtnRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLElement>(null);

  const [viewport, setViewport] = useState(() => ({
    w: window.innerWidth,
    h: window.innerHeight,
  }));

  const pos = position ?? defaultFloatingOrbPosition(snapEdge);
  const safePos = clampFloatingOrbPosition(pos);
  const latestPosRef = useRef(safePos);
  latestPosRef.current = safePos;

  useEffect(() => {
    const onResize = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      setViewport({ w, h });
      if (!position) return;
      const clamped = clampFloatingOrbPosition(position);
      const snapped = snapFloatingOrbPosition(clamped, snapEdge);
      const docked = Math.abs(clamped.x - snapped.x) <= 2;
      onPlacementChange(docked ? snapped : clamped, snapEdge);
    };
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [position, snapEdge]);

  const collapse = () => {
    setExpanded(false);
    requestAnimationFrame(() => orbBtnRef.current?.focus());
  };

  useEffect(() => {
    if (expanded) requestAnimationFrame(() => inputRef.current?.focus());
  }, [expanded]);

  useEffect(() => {
    if (!expanded) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing) return;
      if (e.key === "Escape") {
        e.preventDefault();
        collapse();
        return;
      }
      if (e.key !== "Tab") return;
      const root = panelRef.current;
      if (!root) return;
      const items = [...root.querySelectorAll<HTMLElement>("textarea:not(:disabled), button:not(:disabled)")];
      if (orbBtnRef.current) items.push(orbBtnRef.current);
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      const active = document.activeElement;
      if (e.shiftKey && (active === first || !items.includes(active as HTMLElement))) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (active === last || !items.includes(active as HTMLElement))) {
        e.preventDefault();
        first.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [expanded]);

  const meta = STATE_META[state];
  const stateLabel = orbStateLabel(copy, state);
  const canStop =
    micActive ||
    state === "listening" ||
    state === "transcribing" ||
    state === "thinking" ||
    state === "planning" ||
    state === "executing";
  const ringScale =
    state === "listening" && !reducedMotion
      ? 1 + Math.min(0.45, Math.max(0.06, level * 0.48))
      : 1;

  // Keep panel inside viewport horizontally and vertically
  const panelLeft = safePos.x > window.innerWidth / 2 ? "auto" : "0";
  const panelRight = safePos.x > window.innerWidth / 2 ? "0" : "auto";
  const panelBottom = safePos.y > window.innerHeight / 2 ? "76px" : "auto";
  const panelTop = safePos.y > window.innerHeight / 2 ? "auto" : "76px";
  const narrow = viewport.w <= 960;
  const panelStyle = narrow
    ? undefined
    : { left: panelLeft, right: panelRight, bottom: panelBottom, top: panelTop };

  return (
    <div
      className="orb-root"
      style={{ left: safePos.x, top: safePos.y }}
      data-orb-state={state}
      data-orb-motion={reducedMotion ? "reduced" : "full"}
      data-orb-tone={meta.tone}
      data-expanded={expanded ? "true" : "false"}
      data-snap-edge={snapEdge}
    >
      {expanded && (
        <section
          ref={panelRef}
          className="orb-panel"
          role="dialog"
          aria-modal="true"
          aria-label={copy.orbDialog}
          style={panelStyle}
        >
          <div className="row orb-panel-head">
            <span className="orb-status-pill" aria-live="polite">
              <OrbIcon state={state} />
              {stateLabel}
              {micActive && copy.orbMicOn}
            </span>
            <span className="grow" />
            <button
              type="button"
              aria-label={muted ? copy.orbUnmute : copy.orbMute}
              onClick={onMuteToggle}
            >
              {muted ? <MicOff /> : <Mic />}
            </button>
            <button
              type="button"
              aria-label={copy.orbCollapse}
              onClick={collapse}
            >
              <X />
            </button>
          </div>

          <div className="mode-switch compact" role="group" aria-label={copy.orbModeSelector}>
            {(["ask", "plan", "agent", "research"] as AgentMode[]).map((m) => (
              <button
                key={m}
                type="button"
                aria-pressed={mode === m}
                className={mode === m ? "active" : ""}
                onClick={() => onModeChange(m)}
              >
                {m === "ask"
                  ? copy.modeAsk
                  : m === "plan"
                    ? copy.modePlan
                    : m === "research"
                      ? copy.modeResearch
                      : copy.modeAgent}
              </button>
            ))}
          </div>

          {micActive && (
            <div
              className="meter-bar"
              role="meter"
              aria-label={copy.orbLiveMic}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(Math.min(1, level) * 100)}
            >
              <div
                className="meter-fill"
                style={{ width: `${Math.round(Math.min(1, level) * 100)}%` }}
              />
            </div>
          )}

          {noticeText && <p className="orb-note">{noticeText}</p>}

          <textarea
            ref={inputRef}
            aria-label={copy.orbDraft}
            rows={2}
            placeholder={fillCopy(copy.orbPlaceholder, {
              mode:
                mode === "ask"
                  ? copy.modeAsk
                  : mode === "plan"
                    ? copy.modePlan
                    : mode === "research"
                      ? copy.modeResearch
                      : copy.modeAgent,
            })}
            value={draft}
            disabled={busy}
            onChange={(e) => onDraftChange(e.target.value)}
            onKeyDown={(e) => {
              if (sendsOnEnter(e)) onSubmit();
            }}
          />

          <div className="row orb-actions">
            <button
              type="button"
              onClick={canStop ? onStop : onDictate}
              disabled={busy && !canStop}
            >
              {canStop ? <Square /> : <Mic />}
              {canStop ? copy.stop : copy.orbVoice}
            </button>
            <button type="button" onClick={onHide}>
              {copy.hideOrb}
            </button>
            <span className="grow" />
            <button
              type="button"
              className="primary"
              disabled={busy || !draft.trim() || state === "listening"}
              onClick={onSubmit}
            >
              <ArrowUp />
              {copy.send}
            </button>
          </div>
          <small className="orb-hint">{copy.orbHint}</small>
        </section>
      )}

      <div className="orb-anchor">
        <span
          className="orb-ring"
          aria-hidden="true"
          style={{ transform: `scale(${ringScale})` }}
        />
        <button
          ref={orbBtnRef}
          type="button"
          className="orb-btn"
          aria-expanded={expanded}
          aria-label={fillCopy(copy.orbButton, {
            state: stateLabel,
            mic: micActive ? copy.orbMicActiveSuffix : "",
            action: expanded ? copy.orbCollapseAction : copy.orbExpandAction,
          })}
          onKeyDown={(e) => {
            if (expanded) return;
            const step = e.shiftKey ? 32 : 16;
            const delta =
              e.key === "ArrowLeft"
                ? [-step, 0]
                : e.key === "ArrowRight"
                  ? [step, 0]
                  : e.key === "ArrowUp"
                    ? [0, -step]
                    : e.key === "ArrowDown"
                      ? [0, step]
                      : null;
            if (!delta) return;
            e.preventDefault();
            onPlacementChange(
              clampFloatingOrbPosition({ x: safePos.x + delta[0], y: safePos.y + delta[1] }),
              snapEdge,
            );
          }}
          onPointerDown={(e) => {
            dragRef.current = {
              dx: e.clientX - safePos.x,
              dy: e.clientY - safePos.y,
              moved: false,
              active: true,
            };
            (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
          }}
          onPointerMove={(e) => {
            if (!dragRef.current.active) return;
            const nx = e.clientX - dragRef.current.dx;
            const ny = e.clientY - dragRef.current.dy;
            if (Math.abs(nx - safePos.x) > 4 || Math.abs(ny - safePos.y) > 4) {
              dragRef.current.moved = true;
            }
            const next = clampFloatingOrbPosition({ x: nx, y: ny });
            latestPosRef.current = next;
            onPlacementChange(next, snapEdge);
          }}
          onPointerUp={() => {
            const wasDrag = dragRef.current.moved;
            dragRef.current.active = false;
            if (!wasDrag) return;
            const snapped = snapFloatingOrbAfterDrag(latestPosRef.current);
            if (!snapped.edge) return;
            onPlacementChange(snapped.position, snapped.edge);
          }}
          onPointerCancel={() => {
            dragRef.current.active = false;
            dragRef.current.moved = false;
          }}
          onClick={() => {
            const wasMove = dragRef.current.moved;
            dragRef.current.moved = false;
            if (!wasMove) setExpanded(!expanded);
          }}
        >
          <OrbIcon state={state} />
        </button>
      </div>
    </div>
  );
}
