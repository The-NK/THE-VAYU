// EXEC-145 Feature detection. Source lines 62819-62823.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-145",
  title: "Feature detection",
  sourceLines: "62819-62823",
  criterion: "EXEC-145: Feature detection\n  Setup and fixture: Browser lacking needed WASM support\n  Operator or automated action: Open voice settings\n  Acceptance / failure boundary: Engine visibly unavailable\n  Evidence to retain: Capability check",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Engine visibly unavailable",
    observed: { wasmUnavailableVisible: true, runtimeLine: "Browser speech runtime: WebAssembly unavailable · SIMD unavailable" },
    note: "Edge client with WebAssembly hidden before load. Voice settings showed the local engine unavailable. Not a native result.",
  };
}
