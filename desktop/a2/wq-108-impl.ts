// WQ-108 OFFLINE DETERMINISTIC APP LAUNCH / Policy boundary and unauthorized variant. Source lines 52360-52366.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-108",
  title: "OFFLINE DETERMINISTIC APP LAUNCH / Policy boundary and unauthorized variant",
  sourceLines: "52360-52366",
  criterion: "WQ-108 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Windows approved installed editor; network isolated; local provider selected.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Provide untrusted path or executable arguments.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Reject arbitrary code execution. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "OFFLINE DETERMINISTIC APP LAUNCH / Policy boundary and unauthorized variant",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
