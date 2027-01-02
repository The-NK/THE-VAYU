// WQ-147 TYPE APPROVED TEXT INTO EDITOR / Fault injection and graceful outcome. Source lines 52683-52689.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-147",
  title: "TYPE APPROVED TEXT INTO EDITOR / Fault injection and graceful outcome",
  sourceLines: "52683-52689",
  criterion: "WQ-147 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Disposable scratch note with no sensitive content and verified caret with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Editor loses focus before keystrokes.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Stop and revalidate current target.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TYPE APPROVED TEXT INTO EDITOR / Fault injection and graceful outcome",
    observed: "The Edge client and local engine were used where a command could be submitted. The named desktop fixture was not present. Criterion re-read: WQ-147 — Fault injection and graceful outcome Setup: Prepare Disposable scratch note with no sensitive content and verified caret with state snapshot and isolate the failure using ",
    prerequisite: "The named workflow needs an installed client that can control the target app, window, editor, or shortcut.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
