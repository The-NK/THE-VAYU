// WQ-510 PERFORMANCE AND RESOURCE PRESSURE / Resume and durable state validation. Source lines 55674-55680.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-510",
  title: "PERFORMANCE AND RESOURCE PRESSURE / Resume and durable state validation",
  sourceLines: "55674-55680",
  criterion: "WQ-510 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Cancel during concurrent tasks.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: One task stops without affecting unrelated authorized task.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "PERFORMANCE AND RESOURCE PRESSURE / Resume and durable state validation",
    observed: "A waiting Open Notepad task was cancelled. A separate ask task completed. The ask task was not an in-flight unrelated authorized task, and Notepad did not open.",
    prerequisite: "Two concurrent authorized client tasks were not running.",
    note: "The local cancel did not show one concurrent authorized task continuing after the other stopped.",
  };
}
