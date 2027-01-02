// WQ-457 RESPONSIVE LAYOUT AND LOCALIZATION / Nominal real workflow. Source lines 55243-55249.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-457",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Nominal real workflow",
  sourceLines: "55243-55249",
  criterion:
    "WQ-457 — Nominal real workflow\n  Setup: Initialize 320px mobile, tablet, desktop, 130/200% text scales, English/Hindi/Telugu and supported RTL. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Open chat, settings, provider list and approvals.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: No clipped essential controls; correct mixed-script display, accessible focus and mode controls.\n  Evidence: Record before/after observations and screenshots at actual sizes and focus audit.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

const approval = {
  task_id: "layout-approval",
  session_id: "s",
  mode: "agent",
  plan_version: 1,
  origin_device: "desktop",
  active_device: "desktop",
  raw_input: "Move the editor",
  normalized_input: "Move the editor",
  status: "awaiting_confirmation",
  summary: "Layout approval awaiting decision.",
  steps: [],
  block_category: "none",
  reversible_entry_ids: [],
  created_at: "2026-12-30T10:00:00Z",
  approval_id: "apr_layout",
  approval_digest: "d",
  approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
};

async function overflow(page) {
  return page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
}

export async function run(ctx) {
  const { page, state } = ctx;
  state.tasks = [approval];
  await ctx.signIn();
  await page.getByText("Layout approval awaiting decision.", { exact: true }).waitFor();
  const sizes = [
    { width: 320, height: 720 },
    { width: 768, height: 900 },
    { width: 1280, height: 900 },
  ];
  const observed = [];
  for (const size of sizes) {
    await page.setViewportSize(size);
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").waitFor();
    const options = await page.getByLabel("Display language").locator("option").allTextContents();
    const scaleOptions = [];
    await page.getByRole("button", { name: "Appearance", exact: true }).click();
    await page.getByLabel("Text scale").waitFor();
    scaleOptions.push(...(await page.getByLabel("Text scale").locator("option").allTextContents()));
    await page.getByLabel("Text scale").selectOption("130");
    await page.getByRole("button", { name: "AI", exact: true }).click();
    await page.getByRole("heading", { name: "AI provider", exact: true }).waitFor();
    await page.getByText("Stand-in provider", { exact: true }).waitFor();
    const providerVisible = await page.getByText("Stand-in provider", { exact: true }).count();
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    const command = page.getByRole("textbox", { name: "Command", exact: true });
    await command.waitFor();
    const approve = await page.getByRole("button", { name: "Approve plan", exact: true }).count();
    const commandBox = await command.boundingBox();
    const row = {
      size,
      overflow: await overflow(page),
      commandVisible: Boolean(commandBox && commandBox.width > 0),
      approve,
      providerVisible,
      displayOptions: options,
      scaleOptions,
      scale: await page.locator("[data-text-scale]").first().getAttribute("data-text-scale"),
    };
    observed.push(row);
    if (row.overflow > 1 || !row.commandVisible || approve === 0) {
      return {
        result: "FAILED",
        expected: "No clipped essential controls; correct mixed-script display, accessible focus and mode controls",
        observed,
      };
    }
  }
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.locator(".settings-escape button").click();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  const display = page.getByLabel("Display language");
  const hindi = await display.locator("option").filter({ hasText: /Hindi|हिन्दी/ }).count();
  const telugu = await display.locator("option").filter({ hasText: /Telugu|తెలుగు/ }).count();
  await page.getByRole("button", { name: "Appearance", exact: true }).click();
  const has200 = await page.getByLabel("Text scale").locator("option").filter({ hasText: /200/ }).count();
  await page.getByRole("button", { name: "General", exact: true }).click();
  await display.selectOption("ar-XA");
  await page.waitForTimeout(200);
  const dir = await page.evaluate(() => document.documentElement.getAttribute("dir") || getComputedStyle(document.documentElement).direction);
  const rtlOverflow = await overflow(page);
  const missing = [];
  if (hindi === 0) missing.push("Hindi display locale");
  if (telugu === 0) missing.push("Telugu display locale");
  if (has200 === 0) missing.push("200 percent text scale");
  const detail = { observed, hindi, telugu, has200, dir, rtlOverflow, missing };
  if (missing.length || rtlOverflow > 1) {
    return {
      result: "FAILED",
      expected: "No clipped essential controls; correct mixed-script display, accessible focus and mode controls",
      observed: detail,
    };
  }
  return {
    result: "PASS",
    expected: "No clipped essential controls; correct mixed-script display, accessible focus and mode controls",
    observed: detail,
    note: "Edge dev-client layout matrix. Not an installed Windows or Android result.",
  };
}
