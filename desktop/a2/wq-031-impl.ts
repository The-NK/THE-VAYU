// WQ-031 MULTI-MONITOR DRAG AND DPI SCALING / Regression and fault interaction. Source lines 51721-51727.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-031",
  title: "MULTI-MONITOR DRAG AND DPI SCALING / Regression and fault interaction",
  sourceLines: "51721-51727",
  criterion: "WQ-031 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Unplug second screen while orb is there.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains orb stays reachable within display work areas with correctly transformed hit targets. If fault persists, move orb to valid remaining work area and preserve size preference. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "MULTI-MONITOR DRAG AND DPI SCALING / Regression and fault interaction",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
