// WQ-509 PERFORMANCE AND RESOURCE PRESSURE / Stop, cancellation and safe pause. Source lines 55667-55673.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-509",
  title: "PERFORMANCE AND RESOURCE PRESSURE / Stop, cancellation and safe pause",
  sourceLines: "55667-55673",
  criterion: "WQ-509 \u2014 Stop, cancellation and safe pause\n  Setup: Open the workflow (Performance and resource pressure) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Cancel during concurrent tasks. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "PERFORMANCE AND RESOURCE PRESSURE / Stop, cancellation and safe pause",
    observed: "Two concurrent local Open Notepad commands were submitted. One stayed waiting for the PC and one failed because the PC was busy. Cancel returned cancelled for the waiting task. Notepad did not open. The installed workflow stop control was not observed.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "The local cancel observation is not the WQ workflow result.",
  };
}
