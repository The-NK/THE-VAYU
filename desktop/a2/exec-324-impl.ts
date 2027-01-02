// EXEC-324 Rollback install. Source lines 63859-63863.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-324",
  title: "Rollback install",
  sourceLines: "63859-63863",
  criterion: "EXEC-324: Rollback install\n  Setup and fixture: Known previous version available\n  Operator or automated action: Attempt approved test rollback\n  Acceptance / failure boundary: Compatible state restored or documented non-destructive limitation\n  Evidence to retain: Recovery report",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Rollback install",
    observed: "No installer or third-party replacement was offered or installed. Criterion re-read: EXEC-324: Rollback install Setup and fixture: Known previous version available Operator or automated action: Attempt approved test rollback Acceptance / failure boundary: Compatibl",
    prerequisite: "No installed candidate, previous version, or packaging toolchain is available. Packaging files stay reserved.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
