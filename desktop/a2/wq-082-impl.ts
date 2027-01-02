// WQ-082 CODE-SWITCHING AND TRANSLITERATION / Plan and preview contract. Source lines 52148-52154.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-082",
  title: "CODE-SWITCHING AND TRANSLITERATION / Plan and preview contract",
  sourceLines: "52148-52154",
  criterion: "WQ-082 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Consented synthetic Hinglish and Telugu-English utterances plus reference intents) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Ask Vayu to open permitted app and type a supplied mixed-language note. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim correct content, explicit target and language; no invented words until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CODE-SWITCHING AND TRANSLITERATION / Plan and preview contract",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
