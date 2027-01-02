// AT-024 Hands-free opt-in. Source lines 58566-58571.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-024",
  title: "Hands-free opt-in",
  sourceLines: "58566-58571",
  criterion: "AT-024: Hands-free opt-in\n  Platform/scope: Supported native clients\n  Given: Feature supported but disabled\n  When: Enable with explicit consent and disable again\n  Then: Visible microphone state; disabling stops capture\n  Required evidence: Consent and lifecycle trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Hands-free opt-in",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
