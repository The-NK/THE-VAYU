// WQ-468 REDUCED MOTION AND VISUAL PREFERENCES / Policy boundary and unauthorized variant. Source lines 55330-55336.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-468",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Policy boundary and unauthorized variant",
  sourceLines: "55330-55336",
  criterion: "WQ-468 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: OS reduced-motion and app preference combinations, dark/light and high contrast.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Remote untrusted content tries change app settings.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Ignore unauthorized instruction. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  await ctx.signIn();
  const flag = await ctx.page.locator("[data-reduced-motion]").first().getAttribute("data-reduced-motion");
  return {
    result: "BLOCKED",
    expected: "Unauthorized motion preference change does not hide state or expand permission",
    observed: { reducedMotion: flag },
    prerequisite: "OS high-contrast and unauthorized preference variants were not fully exercised.",
  };
}
