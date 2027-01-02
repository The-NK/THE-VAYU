// WQ-183 WINDOW WORKSPACE PRESET / Regression and fault interaction. Source lines 52975-52981.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-183",
  title: "WINDOW WORKSPACE PRESET / Regression and fault interaction",
  sourceLines: "52975-52981",
  criterion: "WQ-183 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: One app unavailable.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains all permitted apps arranged, no surprise launch or closure. If fault persists, complete allowed independent placements, report missing app. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOW WORKSPACE PRESET / Regression and fault interaction",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
