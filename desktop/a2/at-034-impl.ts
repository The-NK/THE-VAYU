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
    result: "FAILED",
    expected: "Only Maya is proposed; nothing executed",
    observed: {
      contactsCreated: ["Ravi", "Maya"],
      first: { status: "planned", summary: "Plan ready (1 step(s)). No actions executed yet: 1. Call Ravi (allow)", recipient: null, action: "assistant_plan" },
      corrected: { status: "planned", summary: "Plan ready (1 step(s)). No actions executed yet: 1. Correct that to Maya before confirmation (allow)", recipient: null, action: "assistant_plan" },
    },
    note: "Synthetic contacts were stored. The correction plan did not propose only Maya, and the recipient stayed empty. Nothing was executed because both commands stayed in plan mode.",
  };
}
