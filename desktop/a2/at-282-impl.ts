// AT-282 Corrupted weights. Source lines 61329-61334.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-282",
  title: "Corrupted weights",
  sourceLines: "61329-61334",
  criterion: "AT-282: Corrupted weights\n  Platform/scope: Local native/WASM build\n  Given: A model with deliberately changed bytes\n  When: Attempt activation\n  Then: Activation rejected without changing active model\n  Required evidence: Integrity error and original-model status",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Corrupted weights",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
