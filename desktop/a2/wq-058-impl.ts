// WQ-058 SPEECH SAMPLING AND FORMAT / Plan and preview contract. Source lines 51950-51956.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-058",
  title: "SPEECH SAMPLING AND FORMAT / Plan and preview contract",
  sourceLines: "51950-51956",
  criterion: "WQ-058 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Synthetic English, Hindi and Telugu fixtures with known sample rates and channels) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Run local transcription with exact expected test phrases. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim valid PCM conversion and appropriate language selection; actual transcript and metrics recorded until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "SPEECH SAMPLING AND FORMAT / Plan and preview contract",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
