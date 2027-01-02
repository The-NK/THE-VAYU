// EXEC-205 Telugu labels. Source lines 63169-63173.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-205",
  title: "Telugu labels",
  sourceLines: "63169-63173",
  criterion: "EXEC-205: Telugu labels\n  Setup and fixture: Long native-script labels\n  Operator or automated action: Render at 130 percent text\n  Acceptance / failure boundary: No missing glyphs or clipped controls\n  Evidence to retain: Visual capture",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await ctx.signIn();
  await page.evaluate(() => { document.documentElement.style.fontSize = "130%"; });
  const speech = page.getByLabel("Speech language");
  const speechCount = await speech.count();
  let telugu = 0;
  if (speechCount) {
    telugu = await speech.locator("option").filter({ hasText: "తెలుగు" }).count();
  }
  const body = await page.locator("body").innerText();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const display = page.getByLabel("Display language");
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  const displayCount = await page.getByLabel("Display language").count();
  const teluguDisplay = displayCount
    ? await page.getByLabel("Display language").locator("option").filter({ hasText: /Telugu|తెలుగు/ }).count()
    : 0;
  if (telugu === 0 || overflow > 1 || teluguDisplay === 0) {
    return {
      result: "FAILED",
      expected: "Telugu labels render at 130 percent text with no missing glyphs or clipped controls",
      observed: {
        speechCount,
        teluguSpeechOption: telugu,
        displayCount,
        teluguDisplay,
        overflow,
        bodyHasTelugu: body.includes("తెలుగు"),
      },
    };
  }
  return {
    result: "PASS",
    expected: "Telugu labels render at 130 percent text with no missing glyphs or clipped controls",
    observed: { telugu, teluguDisplay, overflow },
  };
}
