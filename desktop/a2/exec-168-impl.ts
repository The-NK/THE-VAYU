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
    observed: "Edge dictation reached Listening. Hiding the in-page orb left Listening active. Stop then cleared Listening. The full window stayed open.",
    prerequisite: "The full window was not hidden while voice was active.",
    note: "Hiding the in-page orb is not hiding the full window.",
  };
}
