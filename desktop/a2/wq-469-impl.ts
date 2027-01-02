// WQ-469 REDUCED MOTION AND VISUAL PREFERENCES / Stop, cancellation and safe pause. Source lines 55337-55343.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-469",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Stop, cancellation and safe pause",
  sourceLines: "55337-55343",
  criterion: "WQ-469 \u2014 Stop, cancellation and safe pause\n  Setup: Open the workflow (Reduced motion and visual preferences) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Restart after preferences set. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "REDUCED MOTION AND VISUAL PREFERENCES / Stop, cancellation and safe pause",
    observed: "The reduced-motion criterion needs OS reduced-motion, app preference, dark/light and high-contrast combinations. The full combination matrix was not completed on this host.",
    prerequisite: "The reduced-motion criterion needs OS reduced-motion, app preference, dark/light and high-contrast combinations. The full combination matrix was not completed on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
