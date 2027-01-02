// EXEC-187 Keyboard launch. Source lines 63064-63068.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-187",
  title: "Keyboard launch",
  sourceLines: "63064-63068",
  criterion: "EXEC-187: Keyboard launch\n  Setup and fixture: Windows client installed\n  Operator or automated action: Navigate from launch to composer without mouse\n  Acceptance / failure boundary: All necessary controls accessible\n  Evidence to retain: Checklist",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Keyboard launch",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
