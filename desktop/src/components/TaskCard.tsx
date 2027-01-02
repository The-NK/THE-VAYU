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
import { AnswerBody, AnswerBoundary } from "./AnswerBody";
import {
  LOCALES,
  fillCopy,
  formatDateTime,
  formatDisplayNumber,
  formatLocalTime,
  stepStatusLabel,
  taskStatusLabel,
  type DisplayLocale,
} from "../i18n";

interface Props {
  task: TaskSession;
  isLatest: boolean;
  busy: boolean;
  approvalStale?: boolean;
  approvalInDialog?: boolean;
  approvedParameters?: string;
  locale: DisplayLocale;
  onSpeak: (text: string) => void;
  onEditDraft: (text: string) => void;
  onCorrect: (text: string) => void;
  onAskInstead: (text: string) => void;
  onRetry: (text: string, mode: "ask" | "plan" | "agent" | "research") => void;
  onBranch: (text: string) => void;
  onApprove: (task: TaskSession) => void;
  onDecline: (task: TaskSession) => void;
  onExecutePlan: (taskId: string) => void;
  onEditStepRecipient: (taskId: string, recipient: string) => void;
  onCancelTask: (taskId: string) => void;
  onStopTask: (taskId: string) => void;
  onVerifyTask: (taskId: string) => void;
  onChooseWindow: (taskId: string, window: string) => void;
  onSwapSides: (task: TaskSession) => void;
  onUndoTask: (taskId: string) => void;
  onUndo: (entryId: string) => void;
  onDeleteThatNote: () => void;
  onReuseAnswer: (text: string) => void;
  feedback?: string;
  onFeedback: (choice: string) => void;
  title?: string;
  pinned?: boolean;
  archived?: boolean;
  onRename: (title: string) => void;
  onPin: () => void;
  onArchive: () => void;
  onExport: () => void;
}

function safePayload(parameters?: Record<string, unknown>) {
  if (!parameters) return "";
  const visible = Object.entries(parameters).filter(
    ([key]) => !/(password|secret|token|credential|api[_-]?key)/i.test(key),
  );
  if (!visible.length) return "";
  return visible.map(([key, value]) => `${key}=${typeof value === "string" ? value : JSON.stringify(value)}`).join(", ");
}

function safeText(value: string | null | undefined, hidden: string) {
  if (!value) return "";
  return value.replace(/\b(password|secret|token|credential|api[_-]?key)\s*[:=]\s*\S+/gi, `$1=${hidden}`);
}

function safeCitationHref(url: string | undefined) {
  if (!url) return "";
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" || parsed.username || parsed.password) return "";
    return parsed.href;
  } catch {
    return "";
  }
}

export function readableTaskCitations(
  task: TaskSession,
  blocked = "Link blocked",
): string[] {
  return (task.citations ?? []).flatMap((item) => {
    if (typeof item === "string") {
      const text = safeText(item, "[hidden]").trim();
      if (!text) return [];
      if (/^[a-z][a-z0-9+.-]*:/i.test(text) && !safeCitationHref(text)) return [`${text} · ${blocked}`];
      return [text];
    }
    const title = safeText(item.title, "[hidden]").trim();
    const domain = safeText(item.domain, "[hidden]").trim();
    const href = safeCitationHref(item.url);
    const parts = [title, domain, href || (item.url ? blocked : "")].filter(Boolean);
    return parts.length ? [parts.join(" · ")] : [];
  });
}

export function spokenTaskText(task: TaskSession, blocked = "Link blocked") {
  const summary = safeText(task.summary, "[hidden]");
  const citations = readableTaskCitations(task, blocked);
  return citations.length ? `${summary} Citations: ${citations.join(". ")}` : summary;
}

export function TaskCard({
  task,
  isLatest,
  busy,
  approvalStale = false,
  approvalInDialog = false,
  approvedParameters,
  locale,
  onSpeak,
  onEditDraft,
  onCorrect,
  onAskInstead,
  onRetry,
  onBranch,
  onApprove,
  onDecline,
  onExecutePlan,
  onEditStepRecipient,
  onCancelTask,
  onStopTask,
  onVerifyTask,
  onChooseWindow,
  onSwapSides,
  onUndoTask,
  onUndo,
  onDeleteThatNote,
  onReuseAnswer,
  feedback,
  onFeedback,
  title,
  pinned = false,
  archived = false,
  onRename,
  onPin,
  onArchive,
  onExport,
}: Props) {
  const [titleDraft, setTitleDraft] = useState(title || "");
  const copy = LOCALES[locale] || LOCALES.en;
  const [expanded, setExpanded] = useState(
    task.status === "planned" || task.status === "awaiting_confirmation",
  );
  const [editingRecipient, setEditingRecipient] = useState(false);
  const [recipientDraft, setRecipientDraft] = useState(
    task.steps[0]?.proposal?.recipient || "",
  );
  const [copied, setCopied] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [opened, setOpened] = useState(false);
  const citations = readableTaskCitations(task, copy.taskLinkBlocked);

  const isMessage = task.steps.some(
    (s) => s.proposal?.action_type === "send_message",
  );
  const ambiguousContacts = task.steps.flatMap((s) => {
    const value = s.proposal?.parameters?.ambiguous_contacts;
    return Array.isArray(value) ? value.filter((item) => typeof item === "string") : [];
  });
  const hasAmbiguous = ambiguousContacts.length > 0;
  const openChoice = task.layout?.targets.find((t) => !t.chosen);
  const approvalExpired = Boolean(
    task.approval_expires_at && Date.parse(task.approval_expires_at) <= Date.now(),
  );
  const approvalBound = Boolean(task.approval_id && task.approval_digest);
  const unfinished = task.steps.some((s) =>
    ["pending", "running", "stopping", "uncertain", "in_progress"].includes(s.status),
  );
  const shownStatus = task.status === "completed" && unfinished ? "uncertain" : task.status;
  const mode = task.mode || "agent";
  const modeLabel =
    mode === "ask"
      ? copy.modeAsk
      : mode === "plan"
        ? copy.modePlan
        : mode === "research"
          ? copy.modeResearch
          : copy.modeAgent;

  return (
    <article className={`task-card status-${task.status}`} id={`task-${task.task_id}`} tabIndex={-1}>
      <div className="row task-meta">
        <span className={`badge mode-${mode}`}>{modeLabel}</span>
        <small className="mono" data-canonical-id={task.task_id}><bdi dir="ltr">{task.task_id}</bdi></small>
        <time dateTime={task.created_at}>{formatDateTime(task.created_at, locale)}</time>
        {task.updated_at && (
          <time dateTime={task.updated_at}>{formatDateTime(task.updated_at, locale)}</time>
        )}
        {typeof task.elapsed_ms === "number" && (
          <small><bdi dir="ltr">{fillCopy(copy.taskElapsed, { ms: formatDisplayNumber(task.elapsed_ms, locale, 1) })}</bdi></small>
        )}
        <span className="grow" />
        <small className="status-label">{taskStatusLabel(copy, shownStatus)}</small>
      </div>

      {task.status === "completed" && unfinished && (
        <p role="status">{copy.taskNotComplete}</p>
      )}
      {task.status === "awaiting_confirmation" && <p role="status">{copy.stageProposal}</p>}
      {task.status === "executing" && <p role="status">{copy.stageAccepted}</p>}
      {approvedParameters && (task.status === "executing" || task.status === "completed" || task.status === "uncertain") && (
        <p role="status">{fillCopy(copy.approvedParameters, { parameters: approvedParameters })}</p>
      )}
      {approvedParameters && task.steps.some((step) => {
        const parameters = step.proposal?.parameters || {};
        const current = Object.entries(parameters)
          .filter(([key]) => !/(password|secret|token|credential|api[_-]?key)/i.test(key))
          .map(([key, value]) => `${key}=${typeof value === "string" ? value : JSON.stringify(value)}`)
          .join(", ");
        return current && !approvedParameters.includes(current);
      }) && <p role="status">{copy.approvedMismatch}</p>}
      {task.status === "completed" && !unfinished && (
        <p role="status">
          {task.steps.some((step) => step.audit_entry_id) ? copy.stageVerified : copy.stageUnverified}
        </p>
      )}
      <p className="vayu-muted">
        {task.active_device === "desktop" || !task.active_device
          ? copy.runsLocally
          : task.active_device === "backend"
            ? copy.runsBackend
            : fillCopy(copy.runsOnDevice, { device: task.active_device })}
      </p>
      {task.status === "blocked" && (
        <div className="review-box" role="status">
          <p>{copy.taskBlockedPlain}</p>
          {task.steps.find((step) => step.decision?.reason)?.decision?.reason && (
            <p>{task.steps.find((step) => step.decision?.reason)?.decision?.reason}</p>
          )}
          <p>{copy.taskBlockedAlternative}</p>
          <button type="button" onClick={() => onAskInstead(task.normalized_input)}>
            {copy.taskAskInstead}
          </button>
        </div>
      )}

      <section aria-label={copy.taskUserText}>
        <small>{copy.taskUserText}</small>
        <h3>{title || task.normalized_input}</h3>
        <small>{task.status === "executing" ? copy.taskKindJob : task.status === "planned" ? copy.taskKindPlan : copy.taskKindConversation}</small>
        <label>
          {copy.taskRename}
          <input aria-label={`${copy.taskRename} ${task.task_id}`} value={titleDraft} onChange={(e) => setTitleDraft(e.target.value)} />
        </label>
        <button type="button" onClick={() => onRename(titleDraft)}>{copy.taskSaveTitle}</button>
        <button type="button" onClick={onPin}>{pinned ? copy.taskUnpin : copy.taskPin}</button>
        <button type="button" onClick={onArchive}>{archived ? copy.taskRestore : copy.taskArchive}</button>
        {task.status === "completed" && <button type="button" onClick={onExport}>{copy.taskExport}</button>}
      </section>
      <section aria-label={copy.taskObjective}>
        <small>{copy.taskObjective}</small>
        <p>{task.normalized_input}</p>
        <p className="vayu-muted">{fillCopy(copy.taskContext, { device: task.active_device || task.origin_device })}</p>
      </section>
      {task.steps.length > 0 && (
        <section aria-label={copy.taskChecklist}>
          <small>{copy.taskChecklist}</small>
          <p role="status">
            {fillCopy(copy.taskProgress, {
              done: task.steps.filter((step) => step.status === "completed" || step.status === "succeeded").length,
              total: task.steps.length,
            })}
          </p>
          <ol>
            {task.steps.map((step) => (
              <li key={`check-${step.step_id}`}>
                {step.proposal?.summary || copy.taskNoToolResult}
                {" · "}
                {stepStatusLabel(copy, step.status)}
                {(step.status === "skipped" || step.status === "failed" || step.decision?.verdict === "hard_block") && step.decision?.reason && (
                  <small> {fillCopy(copy.taskStepReason, { reason: step.decision.reason })}</small>
                )}
                {step.decision?.verdict === "require_confirmation" && <small> {copy.taskNeedsApproval}</small>}
                {(step.proposal?.target_app || step.proposal?.target_path) && (
                  <small> {fillCopy(copy.taskNeedsHardware, { target: step.proposal.target_app || step.proposal.target_path || "" })}</small>
                )}
              </li>
            ))}
          </ol>
        </section>
      )}
      {typeof task.elapsed_ms !== "number" && <p className="vayu-muted">{copy.taskNoEstimate}</p>}
      <section aria-label={copy.taskAssistantOutput}>
        <small>{copy.taskAssistantOutput}</small>
        <AnswerBoundary
          text={safeText(task.summary, copy.taskSecretHidden)}
          copy={{
            copyCode: copy.taskCopyCode,
            copied: copy.taskCopied,
            answerTable: copy.taskAnswerTable,
            linkBlocked: copy.taskLinkBlocked,
            answerRecovered: copy.taskAnswerRecovered,
          }}
        >
          <AnswerBody
            text={safeText(task.summary, copy.taskSecretHidden)}
            copy={{
              copyCode: copy.taskCopyCode,
              copied: copy.taskCopied,
              answerTable: copy.taskAnswerTable,
              linkBlocked: copy.taskLinkBlocked,
              answerRecovered: copy.taskAnswerRecovered,
            }}
          />
        </AnswerBoundary>
        {task.mode === "research" && citations.length === 0 && (
          <p role="status">{copy.taskWeakEvidence}</p>
        )}
        {citations.length > 0 && (
          <section aria-label={copy.taskCitations}>
            <small>{copy.taskCitations}</small>
            <ol>
              {citations.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ol>
          </section>
        )}
        {transcript && (
          <p role="status" aria-label={copy.taskVoiceTranscript}>{transcript}</p>
        )}
      </section>
      {task.steps.length > 0 && (
        <section aria-label={copy.taskToolResults}>
          <small>{copy.taskToolResults}</small>
          <ol>
            {task.steps.map((s) => (
              <li key={s.step_id}>
                <strong>{s.proposal?.action_type || copy.taskNoToolResult}</strong>
                {" · "}
                <span>{stepStatusLabel(copy, s.status)}</span>
                {" · "}
                {safeText(s.result_summary, copy.taskSecretHidden) || copy.taskNoToolResult}
                <small className="mono">{s.step_id}</small>
                {s.audit_entry_id && (
                  <small className="mono">{fillCopy(copy.taskEvidence, { id: s.audit_entry_id })}</small>
                )}
                {s.result_summary && (
                  <small>{safeText(s.result_summary, copy.taskSecretHidden)}</small>
                )}
              </li>
            ))}
          </ol>
        </section>
      )}

      {task.status === "planned" && (
        <div className="review-box">
          <p className="review-title">
            {fillCopy(copy.taskProposedPlan, { version: task.plan_version || 1 })}
          </p>
          <ol>
            {task.steps.map((s) => (
              <li key={s.step_id}>
                <strong>{s.proposal?.action_type || copy.taskNoToolResult}</strong>: {s.proposal?.summary || copy.taskNoToolResult}{" "}
                <small>({(s.decision?.verdict || "pending").replaceAll("_", " ")})</small>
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
              <Play aria-hidden="true" /> {copy.taskRunInAgent}
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => onCancelTask(task.task_id)}
            >
              <Square aria-hidden="true" /> {copy.cancel}
            </button>
          </div>
        </div>
      )}

      {task.status === "awaiting_confirmation" && (
        <div className="review-box warn">
          <p className="review-title">
            <ShieldAlert aria-hidden="true" />{" "}
            {openChoice
              ? copy.taskChooseWindow
              : fillCopy(copy.taskReviewBefore, { version: task.plan_version || 1 })}
          </p>
          {task.note && <p role="status">{task.note}</p>}
          <p className="vayu-muted">{fillCopy(copy.taskExecutesOn, { device: task.active_device || task.origin_device })}</p>
          {approvalExpired && <p role="status">{copy.taskApprovalExpired}</p>}
          {!approvalExpired && !approvalBound && <p role="status">{copy.taskApprovalUnbound}</p>}
          {approvalStale && <p role="status">{copy.taskApprovalInvalidated}</p>}
          {hasAmbiguous && (
            <div className="row" role="group" aria-label={copy.taskWhichContact}>
              <span>{copy.taskWhichContact}</span>
              {ambiguousContacts.map((name) => (
                <button
                  key={name}
                  type="button"
                  disabled={busy}
                  onClick={() => onEditStepRecipient(task.task_id, name)}
                >
                  {name}
                </button>
              ))}
            </div>
          )}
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
              {fillCopy(copy.taskApprovalId, { id: task.approval_id })}
              {task.approval_expires_at
                ? fillCopy(copy.taskExpires, {
                    time: formatLocalTime(task.approval_expires_at, locale),
                  })
                : ""}
            </small>
          )}
          <ol>
            {task.steps.map((s) => (
              <li key={s.step_id}>
                <strong>{s.proposal?.summary || copy.taskNoToolResult}</strong>
                {s.proposal?.recipient && (
                  <span>{fillCopy(copy.taskRecipient, { name: s.proposal.recipient })}</span>
                )}
                {s.proposal?.target_app && (
                  <span>{fillCopy(copy.taskTarget, { target: s.proposal.target_app })}</span>
                )}
                {s.proposal?.target_path && (
                  <span>{fillCopy(copy.taskPath, { path: s.proposal.target_path })}</span>
                )}
                <span>{fillCopy(copy.taskAction, { action: s.proposal?.action_type || copy.taskNoToolResult })}</span>
                {safePayload(s.proposal?.parameters) && (
                  <span>{fillCopy(copy.taskPayload, { payload: safePayload(s.proposal?.parameters) })}</span>
                )}
                {s.decision?.reason && (
                  <span>{fillCopy(copy.taskConsequence, { reason: s.decision.reason })}</span>
                )}
                {s.proposal?.summary && (
                  <span>{fillCopy(copy.expectedChange, { change: s.proposal.summary })}</span>
                )}
                {Array.isArray(s.proposal?.parameters?.postconditions) && (
                  <span>
                    Postconditions: {(s.proposal.parameters.postconditions as unknown[]).map(String).join("; ")}
                  </span>
                )}
                {Array.isArray(s.proposal?.parameters?.candidates) && (
                  <span>
                    Candidates: {(s.proposal.parameters.candidates as unknown[]).map(String).join(", ") || "none listed"}
                  </span>
                )}
                {typeof s.proposal?.parameters?.permissions === "string" && (
                  <span>Permissions: {s.proposal.parameters.permissions}</span>
                )}
                {s.proposal?.action_type === "send_message" && (
                  <span role="status">{copy.taskExternalConsequence}</span>
                )}
              </li>
            ))}
          </ol>

          {editingRecipient && (
            <div className="row edit-recipient-row">
              <input
                aria-label={copy.taskUpdatedRecipient}
                placeholder={copy.taskExactRecipient}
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
                {copy.taskUpdateReverify}
              </button>
            </div>
          )}

          <div className="row">
            {isMessage ? (
              <>
                <span className="vayu-muted">{copy.taskPreviewOnly}</span>
                <span className="vayu-muted">{copy.demoPreview}</span>
              </>
            ) : openChoice || approvalInDialog ? null : (
              <button
                type="button"
                disabled={busy || hasAmbiguous || approvalExpired || !approvalBound || approvalStale}
                className="primary"
                onClick={() => onApprove(task)}
              >
                {copy.approvePlan}
              </button>
            )}
            {task.layout && !openChoice && (
              <button type="button" disabled={busy} onClick={() => onSwapSides(task)}>
                <ArrowLeftRight aria-hidden="true" /> {copy.taskSwapSides}
              </button>
            )}
            {isMessage && (
              <button
                type="button"
                disabled={busy}
                onClick={() => setEditingRecipient((v) => !v)}
              >
                <Edit3 aria-hidden="true" /> {copy.taskEditTarget}
              </button>
            )}
            <button
              type="button"
              disabled={busy}
              onClick={() => onEditDraft(task.normalized_input)}
            >
              {copy.taskEditRequest}
            </button>
            {!approvalInDialog && (
            <button
              type="button"
              disabled={busy}
              onClick={() => onDecline(task)}
            >
              {copy.cancel}
            </button>
            )}
          </div>
        </div>
      )}

      {task.status === "executing" && (
        <div className="row">
          <button type="button" onClick={() => onStopTask(task.task_id)}>
            <Square aria-hidden="true" /> {copy.stop}
          </button>
          <span role="status">{copy.taskStopCheckpoint}</span>
        </div>
      )}

      {task.status === "uncertain" && (
        <div className="review-box warn">
          <p className="review-title">{copy.taskOutcomeUncertain}</p>
          <p>{fillCopy(copy.uncertainKnown, { summary: safeText(task.summary, copy.taskSecretHidden) || copy.taskNoToolResult })}</p>
          <p>{copy.uncertainNeedsCheck}</p>
          <button
            type="button"
            disabled={busy}
            onClick={() => onVerifyTask(task.task_id)}
          >
            {copy.taskVerifyState}
          </button>
        </div>
      )}

      {expanded && task.steps.length > 0 && (
        <div className="timeline-details">
          <small className="mono">
            <bdi dir="ltr">{fillCopy(copy.taskIdDevice, { id: task.task_id, device: task.active_device })}</bdi>
          </small>
          <ol className="step-timeline">
            {task.steps.map((s) => (
              <li key={s.step_id}>
                <span className="step-status">{stepStatusLabel(copy, s.status)}</span>{" "}
                <strong>{s.proposal?.action_type || copy.taskNoToolResult}</strong> —{" "}
                {safeText(s.result_summary || s.proposal?.summary, copy.taskSecretHidden) || copy.taskNoToolResult}
                <div className="vayu-muted">
                  {fillCopy(copy.taskRuleRisk, {
                    rule: s.decision?.rule_id || "",
                    risk: s.decision?.risk_level || "",
                    id: s.step_id,
                  })}
                </div>
              </li>
            ))}
          </ol>
        </div>
      )}

      <div className="row task-actions">
        <button
          type="button"
          aria-label={copy.taskReadAloud}
          onClick={() => {
            const spoken = spokenTaskText(task, copy.taskLinkBlocked);
            setTranscript(spoken);
            onSpeak(spoken);
          }}
        >
          <Volume2 aria-hidden="true" />
        </button>
        {task.status === "completed" && (
          <>
            <button type="button" onClick={() => setOpened(true)}>{copy.taskOpenAnswer}</button>
            <button type="button" onClick={() => onReuseAnswer(safeText(task.summary, copy.taskSecretHidden))}>
              {copy.taskReuseAnswer}
            </button>
          </>
        )}
        {opened && (
          <section aria-label={copy.taskOpenedAnswer}>
            <AnswerBody
              text={safeText(task.summary, copy.taskSecretHidden)}
              copy={{
                copyCode: copy.taskCopyCode,
                copied: copy.taskCopied,
                answerTable: copy.taskAnswerTable,
                linkBlocked: copy.taskLinkBlocked,
                answerRecovered: copy.taskAnswerRecovered,
              }}
            />
          </section>
        )}
        <button
          type="button"
          aria-label={copy.taskCopySummary}
          onClick={() => {
            navigator.clipboard?.writeText(spokenTaskText(task, copy.taskLinkBlocked)).catch(() => {});
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          }}
        >
          <Copy aria-hidden="true" /> {copied ? copy.taskCopied : ""}
        </button>
        <button type="button" onClick={() => onEditDraft(task.normalized_input)}>
          {copy.taskEdit}
        </button>
        <button type="button" onClick={() => onCorrect(task.normalized_input)}>
          {copy.taskCorrect}
        </button>
        <button type="button" onClick={() => onBranch(task.normalized_input)}>
          {copy.taskBranch}
        </button>
        {isLatest && (task.status === "failed" || task.status === "cancelled") && (
          task.mode === "ask" || task.mode === "research" ? (
            !task.undoable && task.reversible_entry_ids.length === 0 ? (
              <button
                type="button"
                disabled={busy}
                onClick={() => onRetry(task.normalized_input, task.mode === "research" ? "research" : "ask")}
              >
                {copy.taskRetry}
              </button>
            ) : (
              <span role="status">{copy.taskRetryNeedsSend}</span>
            )
          ) : (
            <span role="status">{copy.taskRetryNeedsSend}</span>
          )
        )}
        {task.steps.length > 0 && (
          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => setExpanded((v) => !v)}
          >
            {expanded ? <ChevronUp aria-hidden="true" /> : <ChevronDown aria-hidden="true" />}
            {fillCopy(copy.taskSteps, { count: task.steps.length })}
          </button>
        )}
        {task.undoable && (
          <button type="button" disabled={busy} onClick={() => onUndoTask(task.task_id)}>
            <RotateCcw aria-hidden="true" /> {copy.taskPutWindowsBack}
          </button>
        )}
        {task.reversible_entry_ids.map((id, i) => (
          <button
            type="button"
            key={id}
            disabled={busy}
            onClick={() => onUndo(id)}
          >
            <RotateCcw aria-hidden="true" />{" "}
            {task.reversible_entry_ids.length > 1
              ? fillCopy(copy.taskUndoN, { n: i + 1 })
              : copy.taskUndo}
          </button>
        ))}
        {isLatest &&
          task.status === "completed" &&
          task.reversible_entry_ids.length > 0 &&
          task.steps.at(-1)?.proposal?.action_type === "create_note" && (
            <button type="button" onClick={onDeleteThatNote}>
              {copy.taskDeleteNote}
            </button>
          )}
      </div>
      {(task.status === "failed" || task.status === "blocked" || task.status === "uncertain") && (
        <section aria-label={copy.feedbackLabel}>
          <small>{copy.feedbackLabel}</small>
          <div className="row">
            {[copy.feedbackUnclear, copy.feedbackWrong, copy.feedbackSlow, copy.feedbackOther].map((choice) => (
              <button key={choice} type="button" onClick={() => onFeedback(choice)}>{choice}</button>
            ))}
          </div>
          {feedback && <p role="status">{copy.feedbackSaved}</p>}
        </section>
      )}
    </article>
  );
}
