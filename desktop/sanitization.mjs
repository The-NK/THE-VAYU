// Frontend sanitization check for malformed research titles, snippets, and links.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";

const browser = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
});
const page = await browser.newPage();
page.setDefaultTimeout(15000);
const dialogs = [];
page.on("dialog", (dialog) => {
  dialogs.push(dialog.message());
  dialog.dismiss();
});

await page.route("**/research/query", async (route) => {
  await route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({
      research_id: "rsc_fixture",
      query: "Safe",
      source_mode: "fixture",
      status: "completed",
      filters: { domain: "", freshness_days: null },
      answer: {
        text: "Fixture answer",
        grounded: false,
        claim_verification: { verified_numbers: [], unverified_numbers: [] },
      },
      evidence: [
        {
          title: "<img src=x onerror=\"window.__xss=1\">Safe title",
          url: "javascript:window.__xss=1",
          domain: "example.test",
          snippet: "<script>window.__xss=1</script>Safe snippet",
          published_at: "2026-01-01T00:00:00Z",
          source_id: "src_fixture",
          trust_tier: "fixture",
          quarantined: false,
          injection_flags: [],
        },
      ],
      conflict_detected: false,
      injection_quarantined_count: 0,
      retrieved_at: "2026-01-01T00:00:00Z",
      cached: false,
      revision_id: 1,
    }),
  });
});

try {
  await page.goto(process.env.CLIENT || "http://127.0.0.1:4173/");
  await page.getByLabel("Pairing key").fill(process.env.VAYU_PAIRING_KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation", { exact: false }).first().waitFor();
  await page.getByRole("button", { name: "Permissions", exact: true }).click();
  const researchToggle = page
    .getByText("Browser links", { exact: true })
    .locator("../..")
    .getByRole("button");
  if ((await researchToggle.innerText()) === "Revoked") {
    await researchToggle.click();
  }
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await page.getByRole("button", { name: "Research", exact: true }).click();
  await page.getByLabel("Research query").fill("Safe");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByText("Safe snippet", { exact: false }).waitFor();
  const body = await page.locator("body").innerText();
  assert.match(body, /Safe title/);
  assert.match(body, /Safe snippet/);
  assert.equal(await page.locator('[aria-label="Evidence drawer"] script').count(), 0);
  assert.equal(await page.locator('[aria-label="Evidence drawer"] img').count(), 0);
  const hrefs = await page.locator('[aria-label="Evidence drawer"] a').evaluateAll((nodes) =>
    nodes.map((node) => node.getAttribute("href") || ""),
  );
  assert.equal(
    hrefs.some((href) => href.toLowerCase().startsWith("javascript:")),
    false,
  );
  assert.equal(await page.evaluate(() => window.__xss === 1), false);
  assert.deepEqual(dialogs, []);
  console.log("frontend_sanitization_passed");
} finally {
  await browser.close();
}
