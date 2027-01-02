// EXEC-141 Rotation. Source lines 62794-62798.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-141",
  title: "Rotation",
  sourceLines: "62794-62798",
  criterion: "EXEC-141: Rotation\n  Setup and fixture: Recording on physical device\n  Operator or automated action: Rotate activity\n  Acceptance / failure boundary: No duplicate capture session\n  Evidence to retain: Lifecycle record",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Rotation",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
