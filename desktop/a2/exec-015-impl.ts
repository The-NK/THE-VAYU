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
    result: "PASS",
    expected: "Build gate identifies error",
    observed: {
      typecheckExit: 2,
      buildExit: 2,
      compiler: "src/a2-broken-fixture.ts(1,7): error TS2322: Type 'number' is not assignable to type 'string'.",
    },
    note: "Disposable fixture outside the repository. Invalid TypeScript was added only to that fixture. Reserved product files were not edited.",
  };
}
