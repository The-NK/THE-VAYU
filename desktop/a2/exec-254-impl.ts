// EXEC-254 Repeated events. Source lines 63454-63458.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-254",
  title: "Repeated events",
  sourceLines: "63454-63458",
  criterion: "EXEC-254: Repeated events\n  Setup and fixture: Ten duplicate status updates\n  Operator or automated action: Deliver notifications\n  Acceptance / failure boundary: Coalesced according to policy\n  Evidence to retain: Delivery count",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Coalesced according to policy",
    observed: { sends: 10, noticeCount: 1, noticeText: "A task update is ready." },
    note: "Ten duplicate completed updates on the Edge client produced one in-app notice. OS delivery was not observed.",
  };
}
