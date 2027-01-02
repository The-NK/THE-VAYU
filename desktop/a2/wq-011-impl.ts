// WQ-011 TRAY AND FLOATING COMPACT BAR / Fault injection and graceful outcome. Source lines 51561-51567.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-011",
  title: "TRAY AND FLOATING COMPACT BAR / Fault injection and graceful outcome",
  sourceLines: "51561-51567",
  criterion: "WQ-011 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Windows native shell; three ordinary test windows and unlocked user session with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Operating system removes configured shortcut or tray icon.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Offer accessible alternative invocation without trapping user.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TRAY AND FLOATING COMPACT BAR / Fault injection and graceful outcome",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
