// AT-283 License audit. Source lines 61335-61340.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-283",
  title: "License audit",
  sourceLines: "61335-61340",
  criterion: "AT-283: License audit\n  Platform/scope: Local native/WASM build\n  Given: Candidate installer and model pack\n  When: Inspect notices and pinned licenses\n  Then: Required attribution and distribution conditions accounted for\n  Required evidence: Dependency notice list",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "License audit",
    observed: {
      licenseOrNoticeFiles: [],
      installerPresent: false,
      modelPackPresent: false,
    },
    prerequisite: "The freeze tree has no LICENSE or NOTICE file. No candidate installer or model pack is present, and the native toolchain is absent.",
    note: "Source notice search only. Not a completed installer license audit.",
  };
}
