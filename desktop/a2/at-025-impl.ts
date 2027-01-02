// AT-025 Audio format mismatch. Source lines 58572-58577.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-025",
  title: "Audio format mismatch",
  sourceLines: "58572-58577",
  criterion: "AT-025: Audio format mismatch\n  Platform/scope: Backend\n  Given: Unsupported or malformed audio fixture\n  When: Submit to STT endpoint\n  Then: Validated typed error; no unhandled exception\n  Required evidence: Request fixture and test result",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Audio format mismatch",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
