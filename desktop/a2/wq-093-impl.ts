// WQ-093 SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Stop, cancellation and safe pause. Source lines 52235-52241.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-093",
  title: "SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Stop, cancellation and safe pause",
  sourceLines: "52235-52241",
  criterion: "WQ-093 \u2014 Stop, cancellation and safe pause\n  Setup: Open the workflow (Speech duplex, turn taking and barge-in) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Pause mid-utterance. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Stop, cancellation and safe pause",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
