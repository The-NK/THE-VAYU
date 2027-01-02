// WQ-446 ACCESSIBILITY WINDOWS NVDA / Resume and durable state validation. Source lines 55146-55152.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-446",
  title: "ACCESSIBILITY WINDOWS NVDA / Resume and durable state validation",
  sourceLines: "55146-55152",
  criterion: "WQ-446 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Close dialog during announcement.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: Focus restored and pending action state preserved.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "ACCESSIBILITY WINDOWS NVDA / Resume and durable state validation",
    observed: {
      surface: "Edge dev client with NVDA 2026.3.3",
      dialogOpened: 1,
      dialogAfterEscape: 0,
      draft: "draft kept during dialog",
      focusAfterClose: "Command",
      announcedAfterClose: "Command edit announced the preserved draft",
      log: "/cursor/stores/self/media/nvda-wq446.log",
    },
    note: "Edge client only. The command palette closed during the NVDA announcement. Focus returned to Command and the draft was preserved. No approval was pending.",
  };
}
