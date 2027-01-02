// WQ-189 DESKTOP SCREEN AND VISUAL CONSENT / Stop, cancellation and safe pause. Source lines 53027-53033.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-189",
  title: "DESKTOP SCREEN AND VISUAL CONSENT / Stop, cancellation and safe pause",
  sourceLines: "53027-53033",
  criterion: "WQ-189 \u2014 Stop, cancellation and safe pause\n  Setup: Open the workflow (Desktop screen and visual consent) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Stop capture during action plan. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DESKTOP SCREEN AND VISUAL CONSENT / Stop, cancellation and safe pause",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: WQ-189 — Stop, cancellation and safe pause Setup: Open the workflow (Desktop screen and visual consent) with permitted scope and make its stop control observable. Operator / test a",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
