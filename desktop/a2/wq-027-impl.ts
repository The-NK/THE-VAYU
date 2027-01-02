// WQ-027 MULTI-MONITOR DRAG AND DPI SCALING / Fault injection and graceful outcome. Source lines 51693-51699.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-027",
  title: "MULTI-MONITOR DRAG AND DPI SCALING / Fault injection and graceful outcome",
  sourceLines: "51693-51699",
  criterion: "WQ-027 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Windows two monitors with different scale factors; test layouts and disconnected spare with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Unplug second screen while orb is there.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Move orb to valid remaining work area and preserve size preference.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "MULTI-MONITOR DRAG AND DPI SCALING / Fault injection and graceful outcome",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
