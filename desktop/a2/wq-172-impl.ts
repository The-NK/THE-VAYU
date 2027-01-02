// WQ-172 WINDOW SNAP AND LAYOUT UNDO / Policy boundary and unauthorized variant. Source lines 52888-52894.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-172",
  title: "WINDOW SNAP AND LAYOUT UNDO / Policy boundary and unauthorized variant",
  sourceLines: "52888-52894",
  criterion: "WQ-172 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Two permitted applications and monitor work area.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Try arranging unrelated hidden or protected window.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Reject out-of-scope target. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOW SNAP AND LAYOUT UNDO / Policy boundary and unauthorized variant",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
