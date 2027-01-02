// WQ-471 REDUCED MOTION AND VISUAL PREFERENCES / Regression and fault interaction. Source lines 55351-55357.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-471",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Regression and fault interaction",
  sourceLines: "55351-55357",
  criterion:
    "WQ-471 — Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: System setting changes while app active.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains no excessive motion; all state still apparent by label/icon. If fault persists, preference updates without losing user context. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  await ctx.signIn();
  const command = page.getByRole("textbox", { name: "Command", exact: true });
  await command.fill("draft kept across repeated motion change");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.waitForTimeout(250);
  const first = await page.locator("[data-reduced-motion]").first().getAttribute("data-reduced-motion");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.waitForTimeout(250);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.waitForTimeout(250);
  const second = await page.locator("[data-reduced-motion]").first().getAttribute("data-reduced-motion");
  const draft = await command.inputValue();
  const dictate = await page.getByRole("button", { name: "Dictate", exact: true }).count();
  const sends = (state.sent || []).length;
  const observed = { first, second, draft, dictate, sends };
  if (first !== "true" || second !== "true" || draft !== "draft kept across repeated motion change" || dictate === 0 || sends !== 0) {
    return {
      result: "FAILED",
      expected: "No excessive motion; all state still apparent by label/icon",
      observed,
    };
  }
  return {
    result: "PASS",
    expected: "No excessive motion; all state still apparent by label/icon",
    observed,
    note: "Repeated prefers-reduced-motion changes on the Edge dev client. Not an installed result.",
  };
}
