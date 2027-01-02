// WQ-009 TRAY AND FLOATING COMPACT BAR / Nominal real workflow. Source lines 51547-51553.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-009",
  title: "TRAY AND FLOATING COMPACT BAR / Nominal real workflow",
  sourceLines: "51547-51553",
  criterion: "WQ-009 \u2014 Nominal real workflow\n  Setup: Initialize Windows native shell; three ordinary test windows and unlocked user session. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Toggle Vayu from tray and keyboard, expand it, switch away and return.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Native orb visible only according to settings; draft and focus preserved.\n  Evidence: Record before/after observations and hotkey latency, window state and focus transitions.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TRAY AND FLOATING COMPACT BAR / Nominal real workflow",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
