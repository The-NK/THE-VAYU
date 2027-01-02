// WQ-081 CODE-SWITCHING AND TRANSLITERATION / Nominal real workflow. Source lines 52141-52147.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-081",
  title: "CODE-SWITCHING AND TRANSLITERATION / Nominal real workflow",
  sourceLines: "52141-52147",
  criterion: "WQ-081 \u2014 Nominal real workflow\n  Setup: Initialize Consented synthetic Hinglish and Telugu-English utterances plus reference intents. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Ask Vayu to open permitted app and type a supplied mixed-language note.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Correct content, explicit target and language; no invented words.\n  Evidence: Record before/after observations and intent accuracy, clarification rate and edit count.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CODE-SWITCHING AND TRANSLITERATION / Nominal real workflow",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
