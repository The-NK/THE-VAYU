// AT-279 Final premium visual audit. Source lines 60937-60942.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-279",
  title: "Final premium visual audit",
  sourceLines: "60937-60942",
  criterion: "AT-279: Final premium visual audit\n  Platform/scope: All applicable clients\n  Given: Final actual builds available\n  When: Inspect representative onboarding, orb, composer, settings, owner and research views\n  Then: Cohesive, legible, functional layout with documented minor defects and no critical interaction problems\n  Required evidence: Real screenshots and manual checklist",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Final premium visual audit",
    observed: "Edge stand-in screenshots at 1280px covered onboarding, composer, orb panel, settings, owner vault, and research. Overflow was 0. Owner vault showed Failed to load owner vault because the stand-in had no vault payload. The composer repeated Agent is unavailable. Final installed builds were not available.",
    prerequisite: "Final installed Windows and Android builds are not available. The web screenshots are not the full visual audit.",
    note: "Web stand-in screenshots only. Not an installed-client audit.",
  };
}
