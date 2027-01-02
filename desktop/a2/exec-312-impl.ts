// EXEC-312 Disconnect. Source lines 63789-63793.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-312",
  title: "Disconnect",
  sourceLines: "63789-63793",
  criterion: "EXEC-312: Disconnect\n  Setup and fixture: Staging connection drops during task\n  Operator or automated action: Reconnect\n  Acceptance / failure boundary: Safe state recovery and clear progress\n  Evidence to retain: Stream log",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await ctx.signIn();
  await page.getByLabel("Disconnect").click();
  await page.getByLabel("Pairing key").waitFor();
  const conversation = await page.getByText("Conversation", { exact: true }).count();
  if (conversation !== 0) {
    return {
      result: "FAILED",
      expected: "Safe state recovery and clear progress after disconnect",
      observed: { conversation },
    };
  }
  await ctx.signIn();
  return {
    result: "BLOCKED",
    expected: "Staging connection drops during task. Reconnect. Safe state recovery and clear progress.",
    observed: { pairingRestoredAfterDisconnect: true },
    prerequisite: "No staging connection was available. Manual disconnect and a second sign-in were observed on the stand-in client only.",
  };
}
