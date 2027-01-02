// WQ-198 VISUAL GROUNDING FALLBACKS / Resume and durable state validation. Source lines 53100-53106.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-198",
  title: "VISUAL GROUNDING FALLBACKS / Resume and durable state validation",
  sourceLines: "53100-53106",
  criterion: "WQ-198 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Cancel after visual target proposed.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: Reacquire target and approval after resume.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "VISUAL GROUNDING FALLBACKS / Resume and durable state validation",
    observed: "No desktop screenshot fixture was captured through the installed client. Criterion re-read: WQ-198 — Resume and durable state validation Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints. Operator / test acti",
    prerequisite: "An approved desktop capture target and an installed client screen-capture path are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
