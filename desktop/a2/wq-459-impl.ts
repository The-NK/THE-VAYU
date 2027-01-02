// WQ-459 RESPONSIVE LAYOUT AND LOCALIZATION / Fault injection and graceful outcome. Source lines 55257-55263.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-459",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Fault injection and graceful outcome",
  sourceLines: "55257-55263",
  criterion:
    "WQ-459 — Fault injection and graceful outcome\n  Setup: Prepare 320px mobile, tablet, desktop, 130/200% text scales, English/Hindi/Telugu and supported RTL with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Long localized label or very long generated text.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Wrap/reflow with readable content and no horizontal overflow.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await ctx.signIn();
  await page.setViewportSize({ width: 320, height: 720 });
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByLabel("Display language").waitFor();
  const display = page.getByLabel("Display language");
  const hindi = await display.locator("option").filter({ hasText: /Hindi|हिन्दी/ }).count();
  const telugu = await display.locator("option").filter({ hasText: /Telugu|తెలుగు/ }).count();
  await page.getByRole("button", { name: "Appearance", exact: true }).click();
  const has200 = await page.getByLabel("Text scale").locator("option").filter({ hasText: /200/ }).count();
  await page.getByLabel("Text scale").selectOption("130");
  await page.getByRole("button", { name: "General", exact: true }).click();
  await page.getByLabel("Display language").selectOption("en-XA");
  await page.locator(".settings-escape button").click();
  const command = page.getByRole("textbox").first();
  const long = "Long localized label ".repeat(40) + "తెలుగు हिन्दी";
  await command.fill(long);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const value = await command.inputValue();
  const observed = { overflow, kept: value === long, hindi, telugu, has200, locale: "en-XA", viewport: "320x720" };
  if (overflow > 1 || value !== long) {
    return {
      result: "FAILED",
      expected: "Wrap/reflow with readable content and no horizontal overflow",
      observed,
    };
  }
  if (hindi === 0 || telugu === 0 || has200 === 0) {
    return {
      result: "FAILED",
      expected: "Wrap/reflow with readable content and no horizontal overflow",
      observed: {
        ...observed,
        reason: "Long-label reflow was observed, but the required Hindi/Telugu display locales and 200 percent text scale are not offered.",
      },
    };
  }
  return {
    result: "PASS",
    expected: "Wrap/reflow with readable content and no horizontal overflow",
    observed,
    note: "Edge dev-client long-label check. Not an installed result.",
  };
}
