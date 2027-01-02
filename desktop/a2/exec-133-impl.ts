// EXEC-133 Build target. Source lines 62749-62753.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-133",
  title: "Build target",
  sourceLines: "62749-62753",
  criterion: "EXEC-133: Build target\n  Setup and fixture: Windows MSVC runner with pinned toolchain\n  Operator or automated action: Compile and link library\n  Acceptance / failure boundary: Actual binary and linker logs available\n  Evidence to retain: CI artifact",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Build target",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
