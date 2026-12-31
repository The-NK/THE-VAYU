import type { KeyboardEvent } from "react";
import { sessionAccount } from "./api/client";
import type { TaskSession } from "./types";

/** The account's tasks, and which of them this sign-in has already accounted for. */
export interface Work {
  tasks: TaskSession[];
  /** Task ID to the status it had when it became history. Null until the first list arrives. */
  seen: ReadonlyMap<string, string> | null;
  /** Account that owns this list. Null until a task or caller names one. */
  account: string | null;
}

export const NO_WORK: Work = { tasks: [], seen: null, account: null };

const accountsOf = (tasks: TaskSession[]) => [
  ...new Set(tasks.map((task) => task.account_id).filter(Boolean)),
];

const accountOf = (tasks: TaskSession[]) => {
  const ids = accountsOf(tasks);
  return ids.length === 1 ? ids[0]! : null;
};

const scoped = (tasks: TaskSession[], account: string | null) =>
  account ? tasks.filter((task) => !task.account_id || task.account_id === account) : tasks;

export type Focus =
  | { kind: "running" | "review" | "result"; task: TaskSession }
  | { kind: "waiting" | "none"; task?: undefined };

const isRunning = (task: TaskSession) =>
  task.status === "executing" || task.steps.some((step) => step.status === "stopping");

const statuses = (tasks: TaskSession[]) =>
  new Map(tasks.filter((task) => !isRunning(task)).map((task) => [task.task_id, task.status]));

const heldAccount = (work: Work) =>
  sessionAccount() ?? work.account ?? accountOf(work.tasks);

/** The first list after sign-in is history, except for commands already sent from here. */
export function listed(work: Work, tasks: TaskSession[]): Work {
  const held = heldAccount(work);
  // A list that names more than one account is untrusted. Keep the current account only.
  const incomingTasks =
    accountsOf(tasks).length > 1
      ? held
        ? tasks.filter((task) => task.account_id === held)
        : []
      : tasks;
  const incoming = accountOf(incomingTasks);
  // A later list that names a different account is untrusted. Keep the current account.
  if (held && incoming && held !== incoming) {
    return {
      tasks: scoped(work.tasks, held),
      seen: work.seen,
      account: held,
    };
  }
  const account = held ?? incoming;
  const visible = scoped(incomingTasks, account);
  const own = new Set(work.tasks.map((task) => task.task_id));
  return {
    tasks: visible,
    seen: work.seen ?? statuses(visible.filter((task) => !own.has(task.task_id))),
    account,
  };
}

export function answered(work: Work, task: TaskSession): Work {
  const held = heldAccount(work);
  if (held && task.account_id && held !== task.account_id) return work;
  return {
    ...work,
    tasks: [task, ...scoped(work.tasks, held).filter((old) => old.task_id !== task.task_id)],
    account: task.account_id ?? held,
  };
}

/** A shown result becomes history. A request that still needs an answer does not. */
export function acknowledged(work: Work): Work {
  const settled = work.tasks.filter((task) => task.status !== "awaiting_confirmation");
  return { ...work, seen: new Map([...(work.seen ?? []), ...statuses(settled)]) };
}

/**
 * The one task the floating control may show, stop or approve.
 * Running work comes first, then a request that needs an answer, then a new result.
 */
export function focusOf({ tasks, seen }: Work, now: number): Focus {
  const running = tasks.find(isRunning);
  if (running) return { kind: "running", task: running };

  const isNew = (task: TaskSession) => seen?.get(task.task_id) !== task.status;
  const waiting = tasks.filter(
    (task) =>
      task.status === "awaiting_confirmation" &&
      !(Date.parse(task.approval_expires_at ?? "") <= now),
  );
  const review = waiting.find(isNew);
  if (review) return { kind: "review", task: review };
  if (waiting.length) return { kind: "waiting" };

  const latest = tasks.find((task) => task.status !== "awaiting_confirmation");
  return latest && isNew(latest)
    ? { kind: "result", task: latest }
    : { kind: "none" };
}

/** True when this key press should send. Enter that only accepts typed text from an input method doesn't. */
export function sendsOnEnter(event: KeyboardEvent): boolean {
  if (event.key !== "Enter" || event.shiftKey) return false;
  if (event.nativeEvent.isComposing || event.keyCode === 229) return false;
  event.preventDefault();
  return !event.repeat;
}
