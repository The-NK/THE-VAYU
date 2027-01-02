// WQ-057 SPEECH SAMPLING AND FORMAT / Nominal real workflow. Source lines 51943-51949.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-057",
  title: "SPEECH SAMPLING AND FORMAT / Nominal real workflow",
  sourceLines: "51943-51949",
  criterion: "WQ-057 \u2014 Nominal real workflow\n  Setup: Initialize Synthetic English, Hindi and Telugu fixtures with known sample rates and channels. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Run local transcription with exact expected test phrases.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Valid PCM conversion and appropriate language selection; actual transcript and metrics recorded.\n  Evidence: Record before/after observations and wer, command-intent accuracy and asr latency by language.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "SPEECH SAMPLING AND FORMAT / Nominal real workflow",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
