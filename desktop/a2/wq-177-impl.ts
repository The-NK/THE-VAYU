// WQ-177 WINDOW WORKSPACE PRESET / Nominal real workflow. Source lines 52933-52939.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-177",
  title: "WINDOW WORKSPACE PRESET / Nominal real workflow",
  sourceLines: "52933-52939",
  criterion: "WQ-177 \u2014 Nominal real workflow\n  Setup: Initialize Owner-selected study layout with browser, notes and PDF viewer. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Preview preset; open or arrange only approved listed apps.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: All permitted apps arranged, no surprise launch or closure.\n  Evidence: Record before/after observations and plan/results diff and unchanged unrelated windows.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOW WORKSPACE PRESET / Nominal real workflow",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
