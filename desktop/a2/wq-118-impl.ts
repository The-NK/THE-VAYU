// WQ-118 APP DISCOVERY AND DISAMBIGUATION / Resume and durable state validation. Source lines 52440-52446.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-118",
  title: "APP DISCOVERY AND DISAMBIGUATION / Resume and durable state validation",
  sourceLines: "52440-52446",
  criterion: "WQ-118 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Quit after selection, before launch.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: Re-confirm exact app when registration changes.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "APP DISCOVERY AND DISAMBIGUATION / Resume and durable state validation",
    observed: "The Edge client and local engine were used where a command could be submitted. The named desktop fixture was not present. Criterion re-read: WQ-118 — Resume and durable state validation Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints. Operator / test acti",
    prerequisite: "The named workflow needs an installed client that can control the target app, window, editor, or shortcut.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
