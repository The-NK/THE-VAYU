// AT-034 Correction before confirmation. Source lines 58626-58631.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-034",
  title: "Correction before confirmation",
  sourceLines: "58626-58631",
  criterion: "AT-034: Correction before confirmation\n  Platform/scope: Agent\n  Given: Synthetic contacts Ravi and Maya\n  When: Say call Ravi, then correct to Maya before confirmation\n  Then: Only Maya is proposed; nothing executed\n  Required evidence: Plan parameters and zero side effects",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Correction before confirmation",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
