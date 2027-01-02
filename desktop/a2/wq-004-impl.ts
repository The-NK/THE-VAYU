// WQ-004 NATIVE LAUNCH AND VERSION HANDSHAKE / Policy boundary and unauthorized variant. Source lines 51502-51508.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-004",
  title: "NATIVE LAUNCH AND VERSION HANDSHAKE / Policy boundary and unauthorized variant",
  sourceLines: "51502-51508",
  criterion: "WQ-004 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Windows approved test machine; disposable profile, built installer and engine version endpoint.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Attempt to open another user's task ID.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Deny without exposing that task. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "NATIVE LAUNCH AND VERSION HANDSHAKE / Policy boundary and unauthorized variant",
    observed: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    prerequisite: "No installed candidate, MSI/NSIS package, or cargo/tauri toolchain is available. Packaging files stay reserved.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
