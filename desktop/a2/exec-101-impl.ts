// EXEC-101 Untrusted binary. Source lines 62559-62563.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-101",
  title: "Untrusted binary",
  sourceLines: "62559-62563",
  criterion: "EXEC-101: Untrusted binary\n  Setup and fixture: Third-party replacement offered\n  Operator or automated action: Install through manager\n  Acceptance / failure boundary: Rejected unless approved and verified\n  Evidence to retain: Source validation",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Untrusted binary",
    observed: "No installer or third-party replacement was offered or installed. Criterion re-read: EXEC-101: Untrusted binary Setup and fixture: Third-party replacement offered Operator or automated action: Install through manager Acceptance / failure boundary: Rejected unless a",
    prerequisite: "No installed candidate, previous version, or packaging toolchain is available. Packaging files stay reserved.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
