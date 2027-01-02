// WQ-089 SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Nominal real workflow. Source lines 52207-52213.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-089",
  title: "SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Nominal real workflow",
  sourceLines: "52207-52213",
  criterion: "WQ-089 \u2014 Nominal real workflow\n  Setup: Initialize Approved synthetic speech response and mic/headset; playback controls. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Start speaking response, interrupt with stop, give second phrase.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Playback stops and new utterance isolated; no unintended execution.\n  Evidence: Record before/after observations and barge-in latency and playback-capture overlap.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "SPEECH DUPLEX, TURN TAKING AND BARGE-IN / Nominal real workflow",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
