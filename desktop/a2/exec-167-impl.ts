// EXEC-167 Shortcut conflict. Source lines 62944-62948.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-167",
  title: "Shortcut conflict",
  sourceLines: "62944-62948",
  criterion: "EXEC-167: Shortcut conflict\n  Setup and fixture: Another app uses same accelerator\n  Operator or automated action: Trigger configured shortcut\n  Acceptance / failure boundary: Detect conflict or honor explicit binding\n  Evidence to retain: Shortcut log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Shortcut conflict",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
