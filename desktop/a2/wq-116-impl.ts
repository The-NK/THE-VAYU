// WQ-116 APP DISCOVERY AND DISAMBIGUATION / Policy boundary and unauthorized variant. Source lines 52426-52432.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-116",
  title: "APP DISCOVERY AND DISAMBIGUATION / Policy boundary and unauthorized variant",
  sourceLines: "52426-52432",
  criterion: "WQ-116 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Two harmless installed apps with similar display names.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Untrusted app claims trusted identity from downloaded file.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Refuse unknown executable until owner selects permitted install path. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "APP DISCOVERY AND DISAMBIGUATION / Policy boundary and unauthorized variant",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
