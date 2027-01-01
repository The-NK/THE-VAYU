import { useEffect, useRef, useState } from "react";
import { Command, X } from "lucide-react";
import { LOCALES, type DisplayLocale } from "../i18n";

export interface PaletteAction {
  id: string;
  label: string;
  category: string;
  shortcut?: string;
  disabled?: boolean;
  disabledReason?: string;
  run: () => void;
}

interface Props {
  open: boolean;
  locale: DisplayLocale;
  actions: PaletteAction[];
  onClose: () => void;
}

export function CommandPalette({ open, locale, actions, onClose }: Props) {
  const copy = LOCALES[locale] || LOCALES.en;
  const [filter, setFilter] = useState("");
  const [activeIdx, setActiveIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);
  const prevFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (open) {
      prevFocusRef.current = document.activeElement as HTMLElement | null;
      setFilter("");
      setActiveIdx(0);
      window.setTimeout(() => inputRef.current?.focus(), 30);
    } else if (prevFocusRef.current) {
      const target = prevFocusRef.current;
      prevFocusRef.current = null;
      window.setTimeout(() => target.focus?.(), 20);
    }
  }, [open]);

  const q = filter.trim().toLowerCase();
  const filtered = q
    ? actions.filter(
        (a) =>
          a.label.toLowerCase().includes(q) || a.category.toLowerCase().includes(q),
      )
    : actions;

  useEffect(() => {
    setActiveIdx(0);
  }, [filter]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing) return;
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      } else if (e.key === "Tab") {
        const root = cardRef.current;
        if (!root) return;
        const items = [...root.querySelectorAll<HTMLElement>("input, button:not(:disabled)")];
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        const active = document.activeElement;
        if (e.shiftKey && (active === first || !root.contains(active))) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && (active === last || !root.contains(active))) {
          e.preventDefault();
          first.focus();
        }
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIdx((i) => Math.min(Math.max(0, filtered.length - 1), i + 1));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIdx((i) => Math.max(0, i - 1));
      } else if (e.key === "Enter" && filtered[activeIdx]) {
        const chosen = filtered[activeIdx];
        if (!chosen.disabled) {
          e.preventDefault();
          onClose();
          chosen.run();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose, filtered, activeIdx]);

  if (!open) return null;

  return (
    <div
      className="palette-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      onClick={onClose}
    >
      <div ref={cardRef} className="palette-card" onClick={(e) => e.stopPropagation()}>
        <div className="row" style={{ marginBottom: 8 }}>
          <Command aria-hidden="true" />
          <input
            ref={inputRef}
            type="search"
            aria-label={copy.filterCommands}
            placeholder="Jump to mode, tab, or setting… (↑↓ Enter Esc)"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            style={{ flex: 1 }}
          />
          <button type="button" aria-label="Close command palette" onClick={onClose}>
            <X aria-hidden="true" />
          </button>
        </div>
        <div className="palette-list" role="listbox" aria-label="Palette commands">
          {filtered.length === 0 ? (
            <p className="vayu-muted">No matching commands.</p>
          ) : (
            filtered.map((a, idx) => (
              <button
                key={a.id}
                type="button"
                role="option"
                aria-selected={idx === activeIdx}
                disabled={a.disabled}
                className={`palette-item${idx === activeIdx ? " selected" : ""}`}
                onMouseEnter={() => setActiveIdx(idx)}
                onClick={() => {
                  if (a.disabled) return;
                  onClose();
                  a.run();
                }}
              >
                <span>
                  {a.label}
                  {a.disabled && a.disabledReason && (
                    <span className="vayu-muted" style={{ display: "block", fontSize: 11 }}>
                      {a.disabledReason}
                    </span>
                  )}
                </span>
                <span className="row" style={{ gap: 6 }}>
                  {a.shortcut && <kbd>{a.shortcut}</kbd>}
                  <span className="badge">{a.disabled ? "unavailable" : a.category}</span>
                </span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
