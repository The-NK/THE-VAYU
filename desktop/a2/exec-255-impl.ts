// EXEC-255 Private content. Source lines 63459-63463.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-255",
  title: "Private content",
  sourceLines: "63459-63463",
  criterion: "EXEC-255: Private content\n  Setup and fixture: Hidden preview mode\n  Operator or automated action: Receive note notification\n  Acceptance / failure boundary: Sensitive text omitted from lock preview\n  Evidence to retain: Screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Private content",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
