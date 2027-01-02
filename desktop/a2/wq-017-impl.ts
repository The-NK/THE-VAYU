// WQ-017 DESKTOP TOPMOST AND FOCUS / Nominal real workflow. Source lines 51613-51619.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-017",
  title: "DESKTOP TOPMOST AND FOCUS / Nominal real workflow",
  sourceLines: "51613-51619",
  criterion: "WQ-017 \u2014 Nominal real workflow\n  Setup: Initialize Two benign applications; one text editor with unsaved scratch content. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Pin Vayu then unpin and focus chosen editor.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Topmost toggles correctly; editor focus follows deliberate selection.\n  Evidence: Record before/after observations and observed foreground window identity and interaction latency.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DESKTOP TOPMOST AND FOCUS / Nominal real workflow",
    observed: "cargo, the MSVC linker, and vayu-desktop.exe are absent, so the native orb and global shortcut were not started. Criterion re-read: WQ-017 — Nominal real workflow Setup: Initialize Two benign applications; one text editor with unsaved scratch content. Establish the initial actual state, permissions and device c",
    prerequisite: "The installed Windows client and a second ordinary application using the same accelerator are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
