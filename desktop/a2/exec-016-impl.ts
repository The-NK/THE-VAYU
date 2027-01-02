// EXEC-016 Wrong flags. Source lines 62064-62068.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-016",
  title: "Wrong flags",
  sourceLines: "62064-62068",
  criterion: "EXEC-016: Wrong flags\n  Setup and fixture: Misconfigure test selection\n  Operator or automated action: Compare executed tests to manifest\n  Acceptance / failure boundary: Skipped mandatory group reported\n  Evidence to retain: Collected tests",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Wrong flags",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
