// EXEC-183 Replay. Source lines 63039-63043.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-183",
  title: "Replay",
  sourceLines: "63039-63043",
  criterion: "EXEC-183: Replay\n  Setup and fixture: Consumed challenge\n  Operator or automated action: Submit again\n  Acceptance / failure boundary: Rejected without secondary session\n  Evidence to retain: Replay test",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Replay",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
