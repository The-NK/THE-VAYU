// WQ-206 BROWSER LOCAL NAVIGATION / Resume and durable state validation. Source lines 53166-53172.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-206",
  title: "BROWSER LOCAL NAVIGATION / Resume and durable state validation",
  sourceLines: "53166-53172",
  criterion: "WQ-206 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Cancel before navigation completes.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: Report current observed page; no automatic action continuation.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "BROWSER LOCAL NAVIGATION / Resume and durable state validation",
    observed: "The local engine fetched https://docs.python.org/3/ and returned the page title, but no client tab was opened or cancelled. Criterion re-read: WQ-206 — Resume and durable state validation Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints. Operator / test acti",
    prerequisite: "A controlled browser tab or test form that the client can navigate or fill is required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
