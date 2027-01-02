// WQ-428 WINDOWS NATIVE PACKAGING AND UPGRADE / Policy boundary and unauthorized variant. Source lines 55000-55006.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-428",
  title: "WINDOWS NATIVE PACKAGING AND UPGRADE / Policy boundary and unauthorized variant",
  sourceLines: "55000-55006",
  criterion: "WQ-428 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Approved Windows test profile, verified prior and candidate installer artifacts.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Unsigned package presented as signed.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Reject false signing claim and mark test artifact clearly. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOWS NATIVE PACKAGING AND UPGRADE / Policy boundary and unauthorized variant",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
