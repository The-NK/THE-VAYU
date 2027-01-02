// WQ-467 REDUCED MOTION AND VISUAL PREFERENCES / Fault injection and graceful outcome. Source lines 55323-55329.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-467",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Fault injection and graceful outcome",
  sourceLines: "55323-55329",
  criterion:
    "WQ-467 — Fault injection and graceful outcome\n  Setup: Prepare OS reduced-motion and app preference combinations, dark/light and high contrast with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: System setting changes while app active.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Preference updates without losing user context.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await page.emulateMedia({ reducedMotion: "no-preference", colorScheme: "light" });
  await ctx.signIn();
  const command = page.getByRole("textbox", { name: "Command", exact: true });
  await command.fill("draft kept while system motion changes");
  const before = await page.locator("[data-reduced-motion]").first().getAttribute("data-reduced-motion");
  await page.emulateMedia({ reducedMotion: "reduce", colorScheme: "dark" });
  await page.waitForTimeout(300);
  const after = await page.locator("[data-reduced-motion]").first().getAttribute("data-reduced-motion");
  const draft = await command.inputValue();
  const dictate = await page.getByRole("button", { name: "Dictate", exact: true }).count();
  const observed = { before, after, draft, dictate };
  if (after !== "true" || draft !== "draft kept while system motion changes" || dictate === 0) {
    return {
      result: "FAILED",
      expected: "Preference updates without losing user context",
      observed,
    };
  }
  return {
    result: "PASS",
    expected: "Preference updates without losing user context",
    observed,
    note: "Edge prefers-reduced-motion and color-scheme change while the draft stayed in the composer. Not an installed result.",
  };
}
