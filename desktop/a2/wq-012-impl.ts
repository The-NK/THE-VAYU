// WQ-012 TRAY AND FLOATING COMPACT BAR / Policy boundary and unauthorized variant. Source lines 51568-51574.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-012",
  title: "TRAY AND FLOATING COMPACT BAR / Policy boundary and unauthorized variant",
  sourceLines: "51568-51574",
  criterion: "WQ-012 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Windows native shell; three ordinary test windows and unlocked user session.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Attempt to float over protected OS login dialog.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Suspend interactive overlay and hand back to user. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TRAY AND FLOATING COMPACT BAR / Policy boundary and unauthorized variant",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
