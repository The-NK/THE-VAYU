import { useState } from "react";
import {
  ArrowLeftRight,
  ChevronDown,
  ChevronUp,
  Copy,
  Edit3,
  Play,
  RotateCcw,
  ShieldAlert,
  Square,
  Volume2,
} from "lucide-react";
import type { TaskSession } from "../types";
import { LOCALES, formatLocalTime, type DisplayLocale } from "../i18n";

interface Props {
  task: TaskSession;
  isLatest: boolean;
  busy: boolean;
  locale: DisplayLocale;
  onSpeak: (text: string) => void;
  onEditDraft: (text: string) => void;
  onApprove: (task: TaskSession) => void;
  onDecline: (task: TaskSession) => void;
  onExecutePlan: (taskId: string) => void;
  onEditStepRecipient: (taskId: string, recipient: string) => void;
  onCancelTask: (taskId: string) => void;
  onVerifyTask: (taskId: string) => void;
  onChooseWindow: (taskId: string, window: string) => void;
  onSwapSides: (task: TaskSession) => void;
  onUndoTask: (taskId: string) => void;
  onUndo: (entryId: string) => void;
  onDeleteThatNote: () => void;
}

export function TaskCard({
  task,
  isLatest,
  busy,
  locale,
  onSpeak,
  onEditDraft,
  onApprove,
  onDecline,
  onExecutePlan,
  onEditStepRecipient,
  onCancelTask,
  onVerifyTask,
  onChooseWindow,
  onSwapSides,
  onUndoTask,
  onUndo,
  onDeleteThatNote,
}: Props) {
  const [expanded, setExpanded] = useState(
    task.status === "planned" || task.status === "awaiting_confirmation",
  );
  const [editingRecipient, setEditingRecipient] = useState(false);
  const [recipientDraft, setRecipientDraft] = useState(
    task.steps[0]?.proposal.recipient || "",
  );
  const [copied, setCopied] = useState(false);

  const isMessage = task.steps.some(
    (s) => s.proposal.action_type === "send_message",
  );
  const hasAmbiguous = task.steps.some((s) =>
    Boolean(s.proposal.parameters?.ambiguous_contacts),
  );
  const openChoice = task.layout?.targets.find((t) => !t.chosen);
  const modeLabel = (task.mode || "agent").toUpperCase();

  return (
    <article className={`task-card status-${task.status}`}>
      <div className="row task-meta">
        <span className={`badge mode-${task.mode || "agent"}`}>{modeLabel}</span>
        <small>{formatLocalTime(task.created_at, locale)}</small>
        {typeof task.elapsed_ms === "number" && (
          <small>{task.elapsed_ms.toFixed(1)} ms</small>
        )}
        <span className="grow" />
        <small className="status-label">{task.status.replaceAll("_", " ")}</small>
      </div>

      <h3>{task.normalized_input}</h3>
      <p>{task.summary}</p>

      {task.status === "planned" && (
        <div className="review-box">
          <p className="review-title">Proposed plan (v{task.plan_version || 1}) · Not executed</p>
          <ol>
            {task.steps.map((s) => (
              <li key={s.step_id}>
                <strong>{s.proposal.action_type}</strong>: {s.proposal.summary}{" "}
                <small>({s.decision.verdict.replaceAll("_", " ")})</small>
              </li>
            ))}
          </ol>
          <div className="row">
            <button
              type="button"
              className="primary"
              disabled={busy}
              onClick={() => onExecutePlan(task.task_id)}
            >
              <Play aria-hidden="true" /> Run in Agent mode
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => onCancelTask(task.task_id)}
            >
              <Square aria-hidden="true" /> Cancel
            </button>
          </div>
        </div>
      )}

      {task.status === "awaiting_confirmation" && (
        <div className="review-box warn">
          <p className="review-title">
            <ShieldAlert aria-hidden="true" />{" "}
            {openChoice ? "Choose a window" : `Review before approval · v${task.plan_version || 1}`}
          </p>
          {task.note && <p role="status">{task.note}</p>}
          {openChoice && (
            <div className="row" role="group" aria-label={task.summary}>
              {openChoice.choices.map((choice) => (
                <button
                  type="button"
                  key={choice.window}
                  disabled={busy}
                  onClick={() => onChooseWindow(task.task_id, choice.window)}
                >
                  {choice.label}
                </button>
              ))}
            </div>
          )}
          {task.approval_id && (
            <small className="mono">
              Approval ID: {task.approval_id}
              {task.approval_expires_at
                ? ` · Expires ${formatLocalTime(task.approval_expires_at, locale)}`
                : ""}
            </small>
          )}
          <ol>
            {task.steps.map((s) => (
              <li key={s.step_id}>
                <strong>{s.proposal.summary}</strong>
                {s.proposal.recipient && <span> · Recipient: {s.proposal.recipient}</span>}
                {s.proposal.target_path && <span> · Path: {s.proposal.target_path}</span>}
              </li>
            ))}
          </ol>

          {editingRecipient && (
            <div className="row edit-recipient-row">
              <input
                aria-label="Updated recipient"
                placeholder="Exact recipient name"
                value={recipientDraft}
                onChange={(e) => setRecipientDraft(e.target.value)}
              />
              <button
                type="button"
                disabled={busy || !recipientDraft.trim()}
                onClick={() => {
                  onEditStepRecipient(task.task_id, recipientDraft.trim());
                  setEditingRecipient(false);
                }}
              >
                Update &amp; re-verify
              </button>
            </div>
          )}

          <div className="row">
            {isMessage ? (
              <span className="vayu-muted">Preview only · Messaging unavailable</span>
            ) : openChoice ? null : (
              <button
                type="button"
                disabled={busy || hasAmbiguous}
                className="primary"
                onClick={() => onApprove(task)}
              >
                {(LOCALES[locale] || LOCALES.en).approvePlan}
              </button>
            )}
            {task.layout && !openChoice && (
              <button type="button" disabled={busy} onClick={() => onSwapSides(task)}>
                <ArrowLeftRight aria-hidden="true" /> Swap sides
              </button>
            )}
            {isMessage && (
              <button
                type="button"
                disabled={busy}
                onClick={() => setEditingRecipient((v) => !v)}
              >
                <Edit3 aria-hidden="true" /> Edit target
              </button>
            )}
            <button
              type="button"
              disabled={busy}
              onClick={() => onDecline(task)}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {task.status === "executing" && (
        <div className="row">
          <button type="button" disabled={busy} onClick={() => onCancelTask(task.task_id)}>
            <Square aria-hidden="true" /> Stop
          </button>
        </div>
      )}

      {task.status === "uncertain" && (
        <div className="review-box warn">
          <p className="review-title">Outcome uncertain — verify before retrying</p>
          <button
            type="button"
            disabled={busy}
            onClick={() => onVerifyTask(task.task_id)}
          >
            Verify current state
          </button>
        </div>
      )}

      {expanded && task.steps.length > 0 && (
        <div className="timeline-details">
          <small className="mono">
            Task {task.task_id} · Device: {task.active_device}
          </small>
          <ol className="step-timeline">
            {task.steps.map((s) => (
              <li key={s.step_id}>
                <span className="step-status">{s.status}</span>{" "}
                <strong>{s.proposal.action_type}</strong> —{" "}
                {s.result_summary || s.proposal.summary}
                <div className="vayu-muted">
                  Rule: {s.decision.rule_id} · Risk: {s.decision.risk_level} · ID: {s.step_id}
                </div>
              </li>
            ))}
          </ol>
        </div>
      )}

      <div className="row task-actions">
        <button
          type="button"
          aria-label="Read aloud"
          onClick={() => onSpeak(task.summary)}
        >
          <Volume2 aria-hidden="true" />
        </button>
        <button
          type="button"
          aria-label="Copy summary"
          onClick={() => {
            navigator.clipboard?.writeText(task.summary).catch(() => {});
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          }}
        >
          <Copy aria-hidden="true" /> {copied ? "Copied" : ""}
        </button>
        <button type="button" onClick={() => onEditDraft(task.normalized_input)}>
          Edit
        </button>
        {task.steps.length > 0 && (
          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => setExpanded((v) => !v)}
          >
            {expanded ? <ChevronUp aria-hidden="true" /> : <ChevronDown aria-hidden="true" />}
            Steps ({task.steps.length})
          </button>
        )}
        {task.undoable && (
          <button type="button" disabled={busy} onClick={() => onUndoTask(task.task_id)}>
            <RotateCcw aria-hidden="true" /> Put windows back
          </button>
        )}
        {task.reversible_entry_ids.map((id, i) => (
          <button
            type="button"
            key={id}
            disabled={busy}
            onClick={() => onUndo(id)}
          >
            <RotateCcw aria-hidden="true" /> Undo{" "}
            {task.reversible_entry_ids.length > 1 ? i + 1 : ""}
          </button>
        ))}
        {isLatest &&
          task.status === "completed" &&
          task.reversible_entry_ids.length > 0 &&
          task.steps.at(-1)?.proposal.action_type === "create_note" && (
            <button type="button" onClick={onDeleteThatNote}>
              Delete that note
            </button>
          )}
      </div>
    </article>
  );
}
