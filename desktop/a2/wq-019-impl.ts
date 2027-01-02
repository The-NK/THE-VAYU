// WQ-019 DESKTOP TOPMOST AND FOCUS / Fault injection and graceful outcome. Source lines 51627-51633.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-019",
  title: "DESKTOP TOPMOST AND FOCUS / Fault injection and graceful outcome",
  sourceLines: "51627-51633",
  criterion: "WQ-019 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Two benign applications; one text editor with unsaved scratch content with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Target window gains modal dialog while focus plan pending.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Stop and inspect modal before typing.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DESKTOP TOPMOST AND FOCUS / Fault injection and graceful outcome",
    observed: "cargo, the MSVC linker, and vayu-desktop.exe are absent, so the native orb and global shortcut were not started. Criterion re-read: WQ-019 — Fault injection and graceful outcome Setup: Prepare Two benign applications; one text editor with unsaved scratch content with state snapshot and isolate the failure using",
    prerequisite: "The installed Windows client and a second ordinary application using the same accelerator are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
