// EXEC-168 Hidden mic control. Source lines 62949-62953.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-168",
  title: "Hidden mic control",
  sourceLines: "62949-62953",
  criterion: "EXEC-168: Hidden mic control\n  Setup and fixture: Orb active during voice\n  Operator or automated action: Hide full window then press stop\n  Acceptance / failure boundary: Listening ends and indication clears\n  Evidence to retain: Device trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Hidden mic control",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
