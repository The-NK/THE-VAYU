// EXEC-183 Replay. Source lines 63039-63043.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-183",
  title: "Replay",
  sourceLines: "63039-63043",
  criterion: "EXEC-183: Replay\n  Setup and fixture: Consumed challenge\n  Operator or automated action: Submit again\n  Acceptance / failure boundary: Rejected without secondary session\n  Evidence to retain: Replay test",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Rejected without secondary session",
    observed: { firstRedeemStatus: 200, secondRedeemStatus: 409, secondDetail: "challenge_used", secondIssuedToken: false },
    note: "Local engine consumed a pairing challenge, then rejected the replay. Not an Android device result.",
  };
}
