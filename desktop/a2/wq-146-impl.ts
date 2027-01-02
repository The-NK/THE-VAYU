// WQ-146 TYPE APPROVED TEXT INTO EDITOR / Plan and preview contract. Source lines 52676-52682.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-146",
  title: "TYPE APPROVED TEXT INTO EDITOR / Plan and preview contract",
  sourceLines: "52676-52682",
  criterion: "WQ-146 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Disposable scratch note with no sensitive content and verified caret) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Type provided paragraph exactly into current editor; save only if asked. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim expected text in correct document; no unintended file write until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "TYPE APPROVED TEXT INTO EDITOR / Plan and preview contract",
    observed: "Scratch note a2-scratch-note.txt was open in Notepad. Caret was verified at offset 0 of 38. Plan mode returned desktop_type with target Current editor. Save only if asked and text the provided paragraph exactly. Verdict require_confirmation. The note text was unchanged. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
