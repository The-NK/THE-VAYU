// EXEC-163 Move on screen. Source lines 62924-62928.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-163",
  title: "Move on screen",
  sourceLines: "62924-62928",
  criterion: "EXEC-163: Move on screen\n  Setup and fixture: Orb inside primary display\n  Operator or automated action: Drag across usable area\n  Acceptance / failure boundary: Position remains reachable\n  Evidence to retain: Screen recording",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Move on screen",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
