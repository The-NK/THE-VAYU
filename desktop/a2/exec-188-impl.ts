// EXEC-188 Mode selector. Source lines 63069-63073.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-188",
  title: "Mode selector",
  sourceLines: "63069-63073",
  criterion: "EXEC-188: Mode selector\n  Setup and fixture: Screen reader active\n  Operator or automated action: Switch Ask to Research\n  Acceptance / failure boundary: Mode announced with correct state\n  Evidence to retain: Announcement record",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await ctx.signIn();
  const group = page.getByRole("group", { name: "Agent mode" });
  const groupCount = await group.count();
  if (groupCount) {
    await page.getByRole("button", { name: "Ask", exact: true }).click();
    await page.getByRole("button", { name: "Research", exact: true }).click();
  }
  const research = page.getByRole("button", { name: "Research", exact: true });
  const pressed = groupCount ? await research.getAttribute("aria-pressed") : null;
  return {
    result: "BLOCKED",
    expected: "Mode announced with correct state while a screen reader is active",
    observed: { groupCount, researchPressed: pressed },
    prerequisite: "NVDA 2026.3.3 was installed and started, but no audio device was available, eSpeak failed to initialize, and the NVDA log recorded no mode announcement after Ask was switched to Research. aria-pressed is a client observation only.",
  };
}
