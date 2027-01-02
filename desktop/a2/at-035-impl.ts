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
    expected: "Approval invalidated; renewed explicit consent required",
    observed: {
      previewOnly: true,
      approveControl: false,
      approvalBefore: "apr_msg",
      approvalAfter: "apr_msg_2",
      recipientAfter: "Maya",
      staleNotice: false,
      executed: false,
    },
    prerequisite: "The message stayed a preview. No approve control was shown, so the approved-then-correct path was not reached. Recipient edit created approval apr_msg_2 and did not send.",
  };
}
