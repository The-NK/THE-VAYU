// WQ-030 MULTI-MONITOR DRAG AND DPI SCALING / Resume and durable state validation. Source lines 51714-51720.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-030",
  title: "MULTI-MONITOR DRAG AND DPI SCALING / Resume and durable state validation",
  sourceLines: "51714-51720",
  criterion: "WQ-030 \u2014 Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Close and restart after moving orb.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: Restore valid saved position or safe fallback.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "MULTI-MONITOR DRAG AND DPI SCALING / Resume and durable state validation",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
