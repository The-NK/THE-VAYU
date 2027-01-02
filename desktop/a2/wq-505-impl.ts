// WQ-505 PERFORMANCE AND RESOURCE PRESSURE / Nominal real workflow. Source lines 55639-55645.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-505",
  title: "PERFORMANCE AND RESOURCE PRESSURE / Nominal real workflow",
  sourceLines: "55639-55645",
  criterion: "WQ-505 \u2014 Nominal real workflow\n  Setup: Initialize Actual native test device; idle, listening, active and concurrent tasks. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Measure cold startup, hotkey-to-first-paint, response and action completion.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Report p50/p95 and hardware, correctness maintained under load.\n  Evidence: Record before/after observations and latency distributions, memory/cpu and resource cleanup.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "PERFORMANCE AND RESOURCE PRESSURE / Nominal real workflow",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
