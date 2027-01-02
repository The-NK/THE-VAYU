// WQ-025 MULTI-MONITOR DRAG AND DPI SCALING / Nominal real workflow. Source lines 51679-51685.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-025",
  title: "MULTI-MONITOR DRAG AND DPI SCALING / Nominal real workflow",
  sourceLines: "51679-51685",
  criterion: "WQ-025 \u2014 Nominal real workflow\n  Setup: Initialize Windows two monitors with different scale factors; test layouts and disconnected spare. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Drag compact orb across monitor edges, expand, move monitor and restore.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Orb stays reachable within display work areas with correctly transformed hit targets.\n  Evidence: Record before/after observations and monitor coordinates, dpi and actual window bounds.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "MULTI-MONITOR DRAG AND DPI SCALING / Nominal real workflow",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
