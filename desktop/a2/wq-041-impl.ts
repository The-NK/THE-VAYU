// WQ-041 ALWAYS-VISIBLE MICROPHONE STATE / Nominal real workflow. Source lines 51811-51817.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-041",
  title: "ALWAYS-VISIBLE MICROPHONE STATE / Nominal real workflow",
  sourceLines: "51811-51817",
  criterion: "WQ-041 \u2014 Nominal real workflow\n  Setup: Initialize Consented test mic and text chat; default recording disabled. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Enable push-to-talk, record synthetic phrase, stop and mute.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Visible indicator matches OS capture; no raw audio retention by default.\n  Evidence: Record before/after observations and capture indicator correctness and close timing.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ALWAYS-VISIBLE MICROPHONE STATE / Nominal real workflow",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
