// EXEC-169 Dependency lock. Source lines 62959-62963.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-169",
  title: "Dependency lock",
  sourceLines: "62959-62963",
  criterion: "EXEC-169: Dependency lock\n  Setup and fixture: Clean Android CI runner\n  Operator or automated action: Resolve dependency graph\n  Acceptance / failure boundary: No undeclared or unexpected versions\n  Evidence to retain: Dependency report",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Dependency lock",
    observed: {
      localGraphResolved: true,
      configuration: "debugRuntimeClasspath",
      lockfilePresent: false,
      cleanCiRunner: false,
      declaredExamples: {
        coreKtx: "1.15.0",
        lifecycle: "2.8.7",
        okhttp: "4.12.0",
        kotlinxSerialization: "1.7.3",
      },
    },
    prerequisite: "The debug runtime graph resolved on this VM, but the criterion requires a clean Android CI runner. No dependency lockfile is present, and GitHub runners were not started.",
    note: "Local dependency resolution is not a clean CI lock result.",
  };
}
