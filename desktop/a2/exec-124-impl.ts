// EXEC-124 Code switching. Source lines 62694-62698.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-124",
  title: "Code switching",
  sourceLines: "62694-62698",
  criterion: "EXEC-124: Code switching\n  Setup and fixture: English-Telugu mixed sentence\n  Operator or automated action: Compare explicit and automatic modes\n  Acceptance / failure boundary: Report language changes and accuracy\n  Evidence to retain: Mode comparison",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Code switching",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
