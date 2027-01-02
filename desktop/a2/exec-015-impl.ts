// EXEC-015 Frontend broken build. Source lines 62059-62063.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-015",
  title: "Frontend broken build",
  sourceLines: "62059-62063",
  criterion: "EXEC-015: Frontend broken build\n  Setup and fixture: Introduce invalid TypeScript in fixture\n  Operator or automated action: Run typecheck and production build\n  Acceptance / failure boundary: Build gate identifies error\n  Evidence to retain: Compiler output",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Frontend broken build",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
