// WQ-105 OFFLINE DETERMINISTIC APP LAUNCH / Nominal real workflow. Source lines 52339-52345.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-105",
  title: "OFFLINE DETERMINISTIC APP LAUNCH / Nominal real workflow",
  sourceLines: "52339-52345",
  criterion: "WQ-105 \u2014 Nominal real workflow\n  Setup: Initialize Windows approved installed editor; network isolated; local provider selected. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Say or type Open Notepad and show selected app.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Actual trusted executable starts and expected window verified offline.\n  Evidence: Record before/after observations and process/window proof and outbound traffic count.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "OFFLINE DETERMINISTIC APP LAUNCH / Nominal real workflow",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
