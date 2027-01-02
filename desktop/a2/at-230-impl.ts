// AT-230 Localization mixed script. Source lines 60643-60648.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-230",
  title: "Localization mixed script",
  sourceLines: "60643-60648",
  criterion: "AT-230: Localization mixed script\n  Platform/scope: Client/answer\n  Given: Mixed Telugu/English or other supported scripts and technical syntax fixture\n  When: Submit translation or explanation\n  Then: Meaning and technical names preserved within provider capability\n  Required evidence: Bilingual review and visual screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Localization mixed script",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
