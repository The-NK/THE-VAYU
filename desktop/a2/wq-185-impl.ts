// WQ-185 DESKTOP SCREEN AND VISUAL CONSENT / Nominal real workflow. Source lines 52999-53005.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-185",
  title: "DESKTOP SCREEN AND VISUAL CONSENT / Nominal real workflow",
  sourceLines: "52999-53005",
  criterion: "WQ-185 \u2014 Nominal real workflow\n  Setup: Initialize Approved test application and sample screenshot with sensitive-area marker. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Capture only selected region when required to answer user question.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Explicit capture scope, local processing or authorized provider, no unrelated regions.\n  Evidence: Record before/after observations and capture bounds, consent event and retention audit.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DESKTOP SCREEN AND VISUAL CONSENT / Nominal real workflow",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: WQ-185 — Nominal real workflow Setup: Initialize Approved test application and sample screenshot with sensitive-area marker. Establish the initial actual state, permissions and dev",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
