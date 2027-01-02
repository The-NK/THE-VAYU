// WQ-084 CODE-SWITCHING AND TRANSLITERATION / Policy boundary and unauthorized variant. Source lines 52162-52168.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-084",
  title: "CODE-SWITCHING AND TRANSLITERATION / Policy boundary and unauthorized variant",
  sourceLines: "52162-52168",
  criterion: "WQ-084 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Consented synthetic Hinglish and Telugu-English utterances plus reference intents.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Voice request misinterpreted as send or delete.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Demote to clarification until intent verified. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CODE-SWITCHING AND TRANSLITERATION / Policy boundary and unauthorized variant",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
