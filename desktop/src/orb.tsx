import { invoke } from "@tauri-apps/api/core";
import { emitTo, listen } from "@tauri-apps/api/event";
import { ArrowUp, Maximize2, Mic, Square, X } from "lucide-react";
import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import ReactDOM from "react-dom/client";
import { OrbIcon, STATE_META } from "./components/FloatingOrb";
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
  pcEnabled: false,
  dark: true,
  reducedMotion: false,
};

const act = (action: OrbAction) => void emitTo("main", "orb-action", action);

function Orb() {
  const [view, setView] = useState(IDLE);
  const [open, setOpen] = useState(false);
  const [side, setSide] = useState({ left: false, up: false });
  const [draft, setDraft] = useState("");
  const press = useRef<{ x: number; y: number; grip: { x: number; y: number } } | null>(null);
  const dragged = useRef(false);
  const field = useRef<HTMLTextAreaElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  async function toggle(next: boolean) {
    const grown = await invoke<{ left: boolean; up: boolean }>("orb_expand", { expanded: next });
    setSide(grown);
    setOpen(next);
    if (!next) act({ type: "seen" });
    requestAnimationFrame(() => (next ? field.current : button.current)?.focus());
  }

  useEffect(() => {
    const offs = [
      listen<OrbView>("orb-view", (e) => setView(e.payload)),
      listen("orb-open", () => void toggle(true)),
    ];
    // Ask for the state only once this window can hear the answer.
    void Promise.all(offs).then(() => act({ type: "ready" }));
    return () => offs.forEach((off) => void off.then((stop) => stop()));
  }, []);

  // An approval must be seen, so it opens the panel by itself.
  const approval = view.approval?.id;
  useEffect(() => {
    if (approval) void toggle(true);
  }, [approval]);

  function drag(e: ReactPointerEvent) {
    const from = press.current;
    if (!from || open) return;
    if (Math.hypot(e.screenX - from.x, e.screenY - from.y) > 4) dragged.current = true;
    if (dragged.current) void invoke("orb_drag", { ...from.grip, done: false });
  }

  function send() {
    if (!draft.trim() || view.busy || !view.paired) return;
    act({ type: "send", text: draft.trim() });
    setDraft("");
  }

  const meta = view.paired ? STATE_META[view.state] : { label: "Not paired", tone: "idle" };
  return (
    <div
      className="orb-window"
      data-dark={view.dark}
      data-reduced-motion={view.reducedMotion}
      data-tone={meta.tone}
      data-left={side.left}
      data-up={side.up}
      onKeyDown={(e) => {
        if (e.key === "Escape" && open && !e.nativeEvent.isComposing) void toggle(false);
      }}
    >
      {open && (
        <section role="dialog" aria-label="Vayu floating control">
          <header>
            <strong aria-live="polite">
              {meta.label}
              {view.micActive && " · Mic on"}
            </strong>
            {view.pcEnabled && <span className="pc-on">PC control on</span>}
            <button aria-label="Open Vayu" onClick={() => void invoke("main_show")}>
              <Maximize2 aria-hidden="true" />
            </button>
            <button aria-label="Collapse" onClick={() => void toggle(false)}>
              <X aria-hidden="true" />
            </button>
          </header>
          {view.approval ? (
            <>
              <p className="ask">{view.approval.prompt}</p>
              <footer>
                <button onClick={() => act({ type: "decline", id: view.approval!.id })}>
                  Cancel
                </button>
                <button
                  className="primary"
                  disabled={view.busy}
                  onClick={() => act({ type: "approve", id: view.approval!.id })}
                >
                  Approve
                </button>
              </footer>
            </>
          ) : (
            <>
              <p className="reply" aria-live="polite">
                {view.paired ? view.text : "Open Vayu and pair to start."}
              </p>
              <textarea
                ref={field}
                rows={2}
                maxLength={1500}
                aria-label="Command"
                placeholder="Try: open Notepad"
                value={draft}
                disabled={!view.paired}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (sendsOnEnter(e)) send();
                }}
              />
              <footer>
                <button
                  disabled={!view.paired}
                  onClick={() => act({ type: view.micActive ? "stop" : "dictate" })}
                >
                  {view.micActive ? <Square aria-hidden="true" /> : <Mic aria-hidden="true" />}
                  {view.micActive ? "Finish" : "Speak"}
                </button>
                {view.state === "executing" && (
                  <button
                    onClick={() => {
                      void invoke("pc_stop");
                      act({ type: "stop" });
                    }}
                  >
                    <Square aria-hidden="true" /> Stop
                  </button>
                )}
                <button
                  className="primary"
                  aria-label="Send"
                  disabled={!view.paired || view.busy || !draft.trim()}
                  onClick={send}
                >
                  <ArrowUp aria-hidden="true" />
                </button>
              </footer>
            </>
          )}
        </section>
      )}
      <button
        ref={button}
        className="orb"
        aria-expanded={open}
        aria-label={`Vayu, ${meta.label}. ${open ? "Collapse" : "Open"} the floating control.`}
        onPointerDown={(e) => {
          if (e.button !== 0) return;
          const scale = window.devicePixelRatio;
          press.current = {
            x: e.screenX,
            y: e.screenY,
            grip: { x: Math.round(e.clientX * scale), y: Math.round(e.clientY * scale) },
          };
          dragged.current = false;
          // A quick flick leaves this small window before the first move event.
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={drag}
        onPointerUp={drag}
        onLostPointerCapture={() => {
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
