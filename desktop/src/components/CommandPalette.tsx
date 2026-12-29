import { useEffect, useRef, useState } from "react";
import { Command, X } from "lucide-react";

export interface PaletteAction {
  id: string;
  label: string;
  category: string;
  run: () => void;
}

interface Props {
  open: boolean;
  actions: PaletteAction[];
  onClose: () => void;
}

export function CommandPalette({ open, actions, onClose }: Props) {
  const [filter, setFilter] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      setFilter("");
      window.setTimeout(() => inputRef.current?.focus(), 30);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const q = filter.trim().toLowerCase();
  const filtered = q
    ? actions.filter(
        (a) =>
          a.label.toLowerCase().includes(q) || a.category.toLowerCase().includes(q),
      )
    : actions;

  return (
    <div
      className="palette-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      onClick={onClose}
    >
      <div className="palette-card" onClick={(e) => e.stopPropagation()}>
        <div className="row" style={{ marginBottom: 8 }}>
          <Command aria-hidden="true" />
          <input
            ref={inputRef}
            type="search"
            aria-label="Filter commands"
            placeholder="Jump to mode, tab, or setting…"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            style={{ flex: 1 }}
          />
          <button type="button" aria-label="Close command palette" onClick={onClose}>
            <X aria-hidden="true" />
          </button>
        </div>
        <div className="palette-list">
          {filtered.length === 0 ? (
            <p className="vayu-muted">No matching commands.</p>
          ) : (
            filtered.map((a) => (
              <button
                key={a.id}
                type="button"
                className="palette-item"
                onClick={() => {
                  onClose();
                  a.run();
                }}
              >
                <span>{a.label}</span>
                <span className="badge">{a.category}</span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
