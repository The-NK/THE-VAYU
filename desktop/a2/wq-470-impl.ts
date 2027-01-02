// WQ-470 REDUCED MOTION AND VISUAL PREFERENCES / Resume and durable state validation. Source lines 55344-55350.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-470",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Resume and durable state validation",
  sourceLines: "55344-55350",
  criterion: "WQ-470 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Restart after preferences set.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: User preferences persist per account with safe defaults.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAILED",
    expected: "User preferences persist per account with safe defaults",
    observed: {
      defaults: { scale: "100", motion: false, contrast: false },
      accountAAfterReload: { scale: "130", motion: true, contrast: true },
      accountB: { scale: "130", motion: true, contrast: true },
      storedAccountScales: { "acct-a": 130, "acct-b": 130 },
    },
    note: "Edge dev client reload kept account A preferences. A second stand-in account then showed account A's scale, reduced motion, and high contrast instead of safe defaults.",
  };
}
