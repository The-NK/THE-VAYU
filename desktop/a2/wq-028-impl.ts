// WQ-028 MULTI-MONITOR DRAG AND DPI SCALING / Policy boundary and unauthorized variant. Source lines 51700-51706.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-028",
  title: "MULTI-MONITOR DRAG AND DPI SCALING / Policy boundary and unauthorized variant",
  sourceLines: "51700-51706",
  criterion: "WQ-028 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Windows two monitors with different scale factors; test layouts and disconnected spare.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Attempt click based on old monitor coordinate snapshot.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Reject stale target and reacquire. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "MULTI-MONITOR DRAG AND DPI SCALING / Policy boundary and unauthorized variant",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
