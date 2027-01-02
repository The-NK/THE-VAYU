import { useEffect, useRef } from "react";
import type { TaskSession } from "../types";
import { LOCALES, type DisplayLocale } from "../i18n";

interface Props {
  task: TaskSession | null;
  open: boolean;
  busy: boolean;
  approveDisabled: boolean;
  locale: DisplayLocale;
  onApprove: (task: TaskSession) => void;
  onDecline: (task: TaskSession) => void;
  onClose: () => void;
}

export function ApprovalDialog({
  task,
  open,
  busy,
  approveDisabled,
  locale,
  onApprove,
  onDecline,
  onClose,
}: Props) {
  const copy = LOCALES[locale] || LOCALES.en;
  const dialogRef = useRef<HTMLDivElement>(null);
  const returnFocus = useRef<HTMLElement | null>(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;

  useEffect(() => {
    if (!open) return;
    returnFocus.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const root = dialogRef.current;
    root?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        closeRef.current();
        return;
      }
      if (event.key !== "Tab" || !root) return;
      const items = [...root.querySelectorAll<HTMLElement>("button:not(:disabled), input:not(:disabled), textarea:not(:disabled), select:not(:disabled)")];
      if (!items.length) return;
      const firstItem = items[0];
      const lastItem = items[items.length - 1];
      const active = document.activeElement;
      if (event.shiftKey && (active === firstItem || !root.contains(active))) {
        event.preventDefault();
        lastItem.focus();
      } else if (!event.shiftKey && (active === lastItem || !root.contains(active))) {
        event.preventDefault();
        firstItem.focus();
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => {
      window.removeEventListener("keydown", onKey, true);
      const target = returnFocus.current;
      if (target?.isConnected) target.focus();
    };
  }, [open, task?.task_id]);

  if (!open || !task) return null;
  return (
    <div className="approval-backdrop">
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-label={copy.approvalDialog}
        className="approval-dialog"
        tabIndex={-1}
      >
        <h2>{copy.approvalDialog}</h2>
        <p>{task.normalized_input || task.raw_input}</p>
        {task.confirmation_prompt && <p>{task.confirmation_prompt}</p>}
        <div className="row">
          <button
            type="button"
            className="primary"
            disabled={busy || approveDisabled}
            onClick={() => onApprove(task)}
          >
            {copy.approvePlan}
          </button>
          <button type="button" disabled={busy} onClick={() => onDecline(task)}>
            {copy.cancel}
          </button>
          <button type="button" onClick={onClose}>
            {copy.closeApproval}
          </button>
        </div>
      </div>
    </div>
  );
}
