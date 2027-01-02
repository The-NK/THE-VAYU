import { invoke } from "@tauri-apps/api/core";
import { emitTo, listen } from "@tauri-apps/api/event";
import { ArrowLeftRight, ArrowUp, Maximize2, Mic, RotateCcw, Square, X } from "lucide-react";
import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import ReactDOM from "react-dom/client";
import { OrbIcon, STATE_META } from "./components/FloatingOrb";
import { LOCALES, orbStateLabel, type DisplayLocale } from "./i18n";
import type { OrbAction, OrbView } from "./native";
import { sendsOnEnter } from "./session";
import "./styles/tokens.css";
import "./styles/orb.css";

const IDLE: OrbView = {
  paired: false,
  state: "idle",
  busy: false,
  micActive: false,
  text: "",
  approval: null,
  choice: null,
  undo: null,
  pcEnabled: false,
  dark: true,
  reducedMotion: false,
  textScale: 100,
  highContrast: false,
  displayLocale: "en",
};

const act = (action: OrbAction) => void emitTo("main", "orb-action", action);

/** Same step as the in-page orb. The Windows worker owns the native move command. */
function nudgeOrb(e: { key: string; shiftKey: boolean; preventDefault: () => void }) {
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
  if (!delta) return false;
  e.preventDefault();
  void invoke("orb_nudge", { dx: delta[0], dy: delta[1] }).catch(() => {});
  return true;
}

function Orb() {
  const [view, setView] = useState(IDLE);
  const [open, setOpen] = useState(false);
  const [side, setSide] = useState({ left: false, up: false });
  const [draft, setDraft] = useState("");
  const press = useRef<{ x: number; y: number; grip: { x: number; y: number } } | null>(null);
  const dragged = useRef(false);
  const cancelled = useRef(false);
  const field = useRef<HTMLTextAreaElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  async function toggle(next: boolean) {
    const grown = await invoke<{ left: boolean; up: boolean }>("orb_expand", { expanded: next });
    setSide(grown);
    setOpen(next);
    if (!next) act({ type: "seen" });
  }

  const approvalKey = view.approval?.id ?? view.choice?.task ?? "";
  useEffect(() => {
    const id = window.requestAnimationFrame(() => {
      if (!open) {
        button.current?.focus();
        return;
      }
      if (field.current) {
        field.current.focus();
        return;
      }
      const next =
        document.querySelector<HTMLButtonElement>(".orb-window section footer button.primary") ??
        document.querySelector<HTMLButtonElement>(".orb-window section .ask button") ??
        document.querySelector<HTMLButtonElement>(".orb-window section footer button");
      next?.focus();
    });
    return () => window.cancelAnimationFrame(id);
  }, [open, approvalKey]);

  useEffect(() => {
    const offs = [
      listen<OrbView>("orb-view", (e) => setView(e.payload)),
      listen("orb-open", () => void toggle(true)),
    ];
    // Ask for the state only once this window can hear the answer.
    void Promise.all(offs).then(() => act({ type: "ready" }));
    return () => offs.forEach((off) => void off.then((stop) => stop()));
  }, []);

  // A question from Vayu must be seen, so it opens the panel by itself.
  useEffect(() => {
    if (approvalKey) void toggle(true);
  }, [approvalKey]);

  function drag(e: ReactPointerEvent) {
    const from = press.current;
    if (!from || open || cancelled.current) return;
    if (Math.hypot(e.screenX - from.x, e.screenY - from.y) > 4) dragged.current = true;
    if (dragged.current) void invoke("orb_drag", { ...from.grip, done: false });
  }

  function cancelDrag() {
    if (!press.current || !dragged.current || cancelled.current) return false;
    cancelled.current = true;
    dragged.current = false;
    press.current = null;
    void invoke("orb_drag_cancel").catch(() => {});
    return true;
  }

  function send() {
    if (!draft.trim() || view.busy || !view.paired) return;
    act({ type: "send", text: draft.trim() });
    setDraft("");
  }

  const locale: DisplayLocale =
    view.displayLocale === "en-XA" || view.displayLocale === "ar-XA" || view.displayLocale === "te"
      ? view.displayLocale
      : "en";
  const copy = LOCALES[locale] || LOCALES.en;
  const composer = (rows: number, placeholder: string) => (
    <textarea
      ref={field}
      rows={rows}
      maxLength={1500}
      aria-label={copy.nativeOrbCommand}
      placeholder={placeholder}
      value={draft}
      disabled={!view.paired}
      onChange={(e) => setDraft(e.target.value)}
      onKeyDown={(e) => {
        if (sendsOnEnter(e)) send();
      }}
    />
  );
  const speak = (
    <button
      disabled={!view.paired}
      onClick={() => act({ type: view.micActive ? "stop" : "dictate" })}
    >
      {view.micActive ? <Square aria-hidden="true" /> : <Mic aria-hidden="true" />}
      {view.micActive ? copy.nativeOrbFinish : copy.nativeOrbSpeak}
    </button>
  );
  const sendButton = (
    <button
      className="primary"
      aria-label={copy.nativeOrbSend}
      disabled={!view.paired || view.busy || !draft.trim()}
      onClick={send}
    >
      <ArrowUp aria-hidden="true" />
    </button>
  );
  const meta = view.paired ? STATE_META[view.state] : { label: copy.nativeOrbNotPaired, tone: "idle" };
  const stateLabel = view.paired ? orbStateLabel(copy, view.state) : copy.nativeOrbNotPaired;
  return (
    <div
      className="orb-window"
      data-dark={view.dark}
      data-reduced-motion={view.reducedMotion}
      data-text-scale={String(view.textScale ?? 100)}
      data-contrast={view.highContrast ? "high" : "normal"}
      data-tone={meta.tone}
      data-left={side.left}
      data-up={side.up}
      data-open={open}
      data-listening={view.micActive ? "true" : "false"}
      lang={locale === "ar-XA" ? "ar" : locale === "te" ? "te" : "en"}
      dir={locale === "ar-XA" ? "rtl" : "ltr"}
      onKeyDown={(e) => {
        if (e.key === "Escape" && !e.nativeEvent.isComposing && cancelDrag()) {
          e.preventDefault();
          return;
        }
        if (e.key === "Escape" && open && !e.nativeEvent.isComposing) void toggle(false);
        if (open || e.nativeEvent.isComposing) return;
        const target = e.target as HTMLElement;
        if (target.closest("textarea, input, select")) return;
        nudgeOrb(e);
      }}
    >
      {!open && view.micActive && (
        <button
          type="button"
          className="orb-listen-stop"
          aria-label={copy.nativeOrbStopListening}
          onClick={() => act({ type: "stop" })}
        >
          <Square aria-hidden="true" />
          {copy.nativeOrbStop}
        </button>
      )}
      {open && (
        <section role="dialog" aria-label={copy.nativeOrbDialog}>
          <header>
            <strong aria-live="polite">
              {stateLabel}
              {view.micActive && ` · ${copy.nativeOrbMicOn}`}
            </strong>
            {view.pcEnabled && <span className="pc-on">{copy.nativeOrbPcOn}</span>}
            <button aria-label={copy.nativeOrbOpen} onClick={() => void invoke("main_show")}>
              <Maximize2 aria-hidden="true" />
            </button>
            <button aria-label={copy.nativeOrbCollapse} onClick={() => void toggle(false)}>
              <X aria-hidden="true" />
            </button>
          </header>
          {view.approval ? (
            <>
              <div className="ask">
                <p>{view.approval.prompt}</p>
                <p className="note" role="status">
                  {view.approval.note}
                </p>
              </div>
              {view.approval.editable && composer(1, copy.nativeOrbChangeOrAsk)}
              <footer>
                <button onClick={() => act({ type: "decline", id: view.approval!.id })}>
                  {copy.nativeOrbCancel}
                </button>
                {view.approval.editable && (
                  <>
                    <button
                      aria-label={copy.nativeOrbSwap}
                      title={copy.nativeOrbSwap}
                      disabled={view.busy}
                      onClick={() => act({ type: "swap", id: view.approval!.id })}
                    >
                      <ArrowLeftRight aria-hidden="true" />
                    </button>
                    {speak}
                  </>
                )}
                {/* With words typed, Enter and the main button send them. Neither approves. */}
                {view.approval.editable && draft.trim() ? (
                  sendButton
                ) : (
                  <button
                    className="primary"
                    disabled={view.busy}
                    onClick={() => act({ type: "approve", id: view.approval!.id })}
                  >
                    {copy.nativeOrbApprove}
                  </button>
                )}
              </footer>
            </>
          ) : view.choice ? (
            <>
              <div className="ask">
                <p>{view.choice.prompt}</p>
                {view.choice.options.map((option) => (
                  <button
                    key={option.window}
                    disabled={view.busy}
                    onClick={() =>
                      act({ type: "choose", id: view.choice!.task, window: option.window })
                    }
                  >
                    {option.label}
                  </button>
                ))}
              </div>
              <footer>
                <button
                  disabled={view.busy}
                  onClick={() => act({ type: "dismiss", id: view.choice!.task })}
                >
                  {copy.nativeOrbCancel}
                </button>
              </footer>
            </>
          ) : (
            <>
              <p className="reply" aria-live="polite">
                {view.paired ? view.text : copy.nativeOrbPairFirst}
              </p>
              {composer(2, copy.nativeOrbPlaceholder)}
              <footer>
                {speak}
                {view.undo && (
                  <button
                    disabled={view.busy}
                    onClick={() => act({ type: "undo", id: view.undo! })}
                  >
                    <RotateCcw aria-hidden="true" /> {copy.nativeOrbUndo}
                  </button>
                )}
                {view.state === "executing" && (
                  <button
                    onClick={() => {
                      void invoke("pc_stop");
                      act({ type: "stop" });
                    }}
                  >
                    <Square aria-hidden="true" /> {copy.nativeOrbStop}
                  </button>
                )}
                {sendButton}
              </footer>
            </>
          )}
        </section>
      )}
      <button
        ref={button}
        className="orb"
        aria-expanded={open}
        aria-label={copy.nativeOrbButton
          .replace("{state}", stateLabel)
          .replace("{mic}", view.micActive ? copy.nativeOrbMicActive : "")
          .replace("{action}", open ? copy.nativeOrbCollapse : copy.nativeOrbExpand)}
        onKeyDown={(e) => {
          if (open || e.nativeEvent.isComposing) return;
          if (nudgeOrb(e)) e.stopPropagation();
        }}
        onPointerDown={(e) => {
          if (e.button !== 0) return;
          const scale = window.devicePixelRatio;
          press.current = {
            x: e.screenX,
            y: e.screenY,
            grip: { x: Math.round(e.clientX * scale), y: Math.round(e.clientY * scale) },
          };
          dragged.current = false;
          cancelled.current = false;
          // A quick flick leaves this small window before the first move event.
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={drag}
        onPointerUp={drag}
        onPointerCancel={() => {
          cancelDrag();
        }}
        onLostPointerCapture={() => {
          if (cancelled.current) {
            cancelled.current = false;
            press.current = null;
            return;
          }
          if (press.current && dragged.current) {
            void invoke("orb_drag", { ...press.current.grip, done: true });
          }
          press.current = null;
        }}
        onClick={(e) => {
          // Keyboard clicks have detail 0 and never follow a drag.
          if (e.detail === 0 || !dragged.current) void toggle(!open);
        }}
      >
        <OrbIcon state={view.paired ? view.state : "idle"} />
      </button>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(<Orb />);
