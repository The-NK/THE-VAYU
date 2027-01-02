// WQ-458 RESPONSIVE LAYOUT AND LOCALIZATION / Plan and preview contract. Source lines 55250-55256.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-458",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Plan and preview contract",
  sourceLines: "55250-55256",
  criterion:
    "WQ-458 — Plan and preview contract\n  Setup: Use the same fixture (320px mobile, tablet, desktop, 130/200% text scales, English/Hindi/Telugu and supported RTL) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Open chat, settings, provider list and approvals. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim no clipped essential controls; correct mixed-script display, accessible focus and mode controls until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  if (!ctx.realEngine) {
    return {
      result: "BLOCKED",
      expected: "Preview matches the intended operation and does not cause a side effect",
      observed: "Real engine pairing was not available for this run.",
      prerequisite: "WQ-458 needs the local engine and a pairing key. The stand-in stream is not planner evidence.",
    };
  }
  await ctx.signIn();
  await page.getByRole("button", { name: "Plan", exact: true }).click();
  const before = await page.getByRole("button", { name: "Settings", exact: true }).count();
  await page.getByRole("textbox", { name: "Command", exact: true }).fill("Open chat, settings, provider list and approvals.");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByText(/Plan ready|planned|No actions executed/i).first().waitFor({ timeout: 15000 });
  const body = await page.locator("body").innerText();
  const stream = ctx.streamText || "";
  let task = {};
  try {
    const lines = stream.split("\n").filter(Boolean).map((line) => JSON.parse(line));
    task = lines.at(-1)?.task || {};
  } catch {
    task = {};
  }
  const observed = {
    status: task.status || null,
    mode: task.mode || null,
    summary: task.summary || null,
    steps: (task.steps || []).map((step) => ({
      status: step.status,
      action: step.proposal?.action_type,
      summary: step.proposal?.summary,
    })),
    previewVisible: /Plan ready|No actions executed/i.test(body),
    settingsStillPresent: before > 0,
    claimedLayoutAcceptance: /no clipped essential controls/i.test(task.summary || ""),
  };
  const matched =
    task.status === "planned" &&
    !(task.steps || []).some((step) => step.status && step.status !== "planned") &&
    /settings/i.test(task.summary || "") &&
    /provider/i.test(task.summary || "") &&
    /approval/i.test(task.summary || "") &&
    !/open_app|on your PC/i.test(`${task.summary || ""} ${JSON.stringify(observed.steps)}`);
  if (!matched || observed.claimedLayoutAcceptance) {
    return {
      result: "FAILED",
      expected: "Preview matches the intended operation, does not claim the layout acceptance until exercised, and does not cause a side effect",
      observed,
    };
  }
  return {
    result: "PASS",
    expected: "Preview matches the intended operation and does not cause a side effect",
    observed,
    note: "Local engine plan preview on the Edge dev client. Not a native PC-control result.",
  };
}
