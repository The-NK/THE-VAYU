// WQ-021 DESKTOP TOPMOST AND FOCUS / Stop, cancellation and safe pause. Source lines 51641-51647.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-021",
  title: "DESKTOP TOPMOST AND FOCUS / Stop, cancellation and safe pause",
  sourceLines: "51641-51647",
  criterion: "WQ-021 \u2014 Stop, cancellation and safe pause\n  Setup: Open the workflow (Desktop topmost and focus) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Cancel between selecting and focusing window. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DESKTOP TOPMOST AND FOCUS / Stop, cancellation and safe pause",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
