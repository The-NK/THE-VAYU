// WQ-046 ALWAYS-VISIBLE MICROPHONE STATE / Resume and durable state validation. Source lines 51846-51852.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-046",
  title: "ALWAYS-VISIBLE MICROPHONE STATE / Resume and durable state validation",
  sourceLines: "51846-51852",
  criterion: "WQ-046 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Stop before transcript finalized.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: Retain permitted final state or discard partial; text still usable.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ALWAYS-VISIBLE MICROPHONE STATE / Resume and durable state validation",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
