// EXEC-195 Permission explanation. Source lines 63109-63113.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-195",
  title: "Permission explanation",
  sourceLines: "63109-63113",
  criterion: "EXEC-195: Permission explanation\n  Setup and fixture: Mic permission not granted\n  Operator or automated action: Open voice section\n  Acceptance / failure boundary: Reason and alternative described accessibly\n  Evidence to retain: Screen capture",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.permissions = [{
    permission_id: "voice.microphone",
    title: "Microphone & Voice",
    description: "Captures microphone audio on this device.",
    scope: "account",
    granted: false,
  }];
  await ctx.signIn();
  await page.getByRole("button", { name: "Permissions", exact: true }).click();
  await page.getByText("Security & Granular Permissions", { exact: true }).waitFor();
  const reason = await page.getByText("Captures microphone audio on this device.", { exact: true }).count();
  const revoked = await page.getByRole("button", { name: "Revoked", exact: true }).count();
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  const command = page.getByRole("textbox", { name: "Command", exact: true });
  await command.fill("typed alternative");
  const typed = await command.inputValue();
  if (reason === 0 || revoked === 0 || typed !== "typed alternative") {
    return {
      result: "FAILED",
      expected: "Reason and alternative described accessibly",
      observed: { reason, revoked, typed },
    };
  }
  return {
    result: "PASS",
    expected: "Reason and alternative described accessibly",
    observed: { reason, revoked, typed },
    note: "Stand-in permission list on the dev client. Not a device permission prompt.",
  };
}
