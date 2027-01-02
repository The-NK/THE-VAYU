// AT-035 Correction after confirmation. Source lines 58632-58637.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-035",
  title: "Correction after confirmation",
  sourceLines: "58632-58637",
  criterion: "AT-035: Correction after confirmation\n  Platform/scope: Agent\n  Given: Synthetic external message proposed and approved\n  When: Change recipient before execution\n  Then: Approval invalidated; renewed explicit consent required\n  Required evidence: Approval IDs and action ledger",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Correction after confirmation",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
