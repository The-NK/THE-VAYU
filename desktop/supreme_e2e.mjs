// Supreme end-to-end verification in Chromium against a live disposable FastAPI engine.
// Covers: non-owner RBAC isolation, Owner AI Vault write-only lifecycle, Settings search,
// Command Palette (Ctrl+Shift+P), live Wikipedia grounded research + XSS check + filter
// persistence, axe-core accessibility, responsive overflow, and controlled slow-network AT-100.
import { chromium } from "playwright-core";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";
import path from "node:path";

const CLIENT = process.env.CLIENT || "http://127.0.0.1:8080";
const ENGINE = process.env.ENGINE || "http://127.0.0.1:8420";
const OWNER_KEY = process.env.VAYU_PAIRING_KEY;
const USER_B_KEY = process.env.USER_B_KEY;
const SCREENS_DIR = path.resolve(process.env.SCREENS_DIR || "../docs/screens");
assert(OWNER_KEY && USER_B_KEY, "Set VAYU_PAIRING_KEY and USER_B_KEY");

const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/google-chrome",
  args: ["--use-fake-device-for-media-stream"],
});

async function scan(page, label) {
  const { violations } = await new AxeBuilder({ page }).analyze();
  assert.equal(
    violations.length,
    0,
    `axe violations on ${label}: ${JSON.stringify(violations.map((v) => [v.id, v.nodes[0]?.html?.slice(0, 100)]))}`,
  );
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth + 1,
  );
  assert.equal(overflow, false, `horizontal overflow on ${label}`);
  console.log(`  OK axe+overflow: ${label}`);
}

try {
  const context = await browser.newContext({
    viewport: { width: 1400, height: 940 },
    permissions: [],
  });
  const page = await context.newPage();
  page.setDefaultTimeout(20000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", (d) => d.accept());

  // 1. Non-owner (user_b) isolation check
  await page.goto(CLIENT);
  await page.getByLabel("Pairing key").fill(USER_B_KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation").first().waitFor();
  const skipBtn = page.getByRole("button", { name: "Skip onboarding" });
  if (await skipBtn.isVisible()) await skipBtn.click();

  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("heading", { name: "Settings" }).waitFor();
  const ownerTabVisible = await page
    .getByRole("button", { name: "Owner AI Vault" })
    .isVisible()
    .catch(() => false);
  assert.equal(ownerTabVisible, false, "Non-owner MUST NOT see Owner AI Vault tab");
  console.log("  OK non-owner UI hides Owner AI Vault");

  // Direct API check with user_b token must return 403
  const pairRes = await fetch(`${ENGINE}/pair`, {
    method: "POST",
    headers: { Authorization: `Bearer ${USER_B_KEY}` },
  });
  assert.equal(pairRes.status, 200);
  const userTok = (await pairRes.json()).token;
  const forbiddenRes = await fetch(`${ENGINE}/owner/credentials`, {
    headers: { Authorization: `Bearer ${userTok}` },
  });
  assert.equal(forbiddenRes.status, 403);
  console.log("  OK non-owner HTTP 403 on /owner/credentials");

  // Disconnect user_b
  await page.getByRole("button", { name: "Disconnect", exact: true }).click();
  await page.getByLabel("Pairing key").waitFor();

  // 2. Owner pairing & Owner AI Vault write-only lifecycle
  await page.getByLabel("Pairing key").fill(OWNER_KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation").first().waitFor();
  const skipBtn2 = page.getByRole("button", { name: "Skip onboarding" });
  if (await skipBtn2.isVisible()) await skipBtn2.click();

  await page.getByRole("button", { name: "Settings", exact: true }).click();

  // Settings search (R74.05)
  const searchSettings = page.getByLabel("Search settings");
  await searchSettings.fill("voice");
  await page.getByRole("button", { name: "Voice", exact: true }).waitFor();
  const aiHidden = await page
    .getByRole("button", { name: "AI", exact: true })
    .isVisible()
    .catch(() => false);
  assert.equal(aiHidden, false, "Settings search should filter out unrelated tabs");
  await searchSettings.fill("");
  console.log("  OK R74.05 Settings search filters sections");

  await page.getByRole("button", { name: "Owner AI Vault" }).click();
  await page.getByText("Owner AI Vault (Owner-Only)").waitFor();
  await scan(page, "owner-vault-empty");

  const syntheticSecret = "sk-e2e-synthetic-9876543210";
  await page.getByLabel("Credential label").fill("E2E Synthetic Key");
  await page.getByLabel("API secret value").fill(syntheticSecret);
  await page.getByRole("button", { name: "Save credential" }).click();
  await page.getByText("E2E Synthetic Key").first().waitFor();

  const clearedVal = await page.getByLabel("API secret value").inputValue();
  assert.equal(clearedVal, "", "Secret input must clear immediately after submit");
  const domText = await page.evaluate(() => document.body.innerHTML);
  assert.equal(domText.includes(syntheticSecret), false, "Raw secret must NEVER appear in DOM");
  const lsDump = await page.evaluate(() => JSON.stringify(localStorage));
  assert.equal(lsDump.includes(syntheticSecret), false, "Raw secret must NEVER appear in localStorage");
  console.log("  OK Owner AI Vault write-only add & secret-free DOM/localStorage");

  await page.screenshot({ path: path.join(SCREENS_DIR, "owner-vault.png"), fullPage: true });

  await page.getByRole("button", { name: "Test", exact: true }).first().click();
  await page.getByText(/Offline validation passed/i).waitFor();
  await page.getByRole("button", { name: "Impact", exact: true }).first().click();
  await page.getByText(/Impact preview/i).waitFor();
  await page.getByRole("button", { name: "Revoke E2E Synthetic Key" }).click();
  await page.getByText("No credentials match the current filter.").waitFor();
  console.log("  OK Owner AI Vault test, impact preview, and immediate revoke");

  // 3. Command Palette (Ctrl+Shift+P) -> Research mode
  await page.keyboard.press("Control+Shift+P");
  await page.getByRole("dialog", { name: "Command palette" }).waitFor();
  await page.getByLabel("Filter commands").fill("Research");
  await page.getByRole("option", { name: /Switch to Research mode/i }).click();
  await page.getByLabel("Research query").waitFor();
  console.log("  OK Command Palette Ctrl+Shift+P -> Research mode");

  // 4. Live Wikipedia Grounded Research & filter persistence
  await page.getByLabel("Domain filter").fill("wikipedia.org");
  await page.getByLabel("Research query").fill("Python programming language");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByText(/Retrieved evidence \([1-9]\d*\)/).waitFor({ timeout: 45000 });
  const citation = page.locator(".evidence-list article").first();
  await citation.waitFor();
  const passage = (await citation.locator("p").first().innerText()).trim();
  const sourceUrl = await citation.getByRole("link", { name: /Source/ }).getAttribute("href");
  assert.ok(sourceUrl && sourceUrl.includes("wikipedia.org"), "Citation must point at the Wikipedia document");
  assert.ok(passage.length >= 80, "Citation must quote a passage from the opened document");
  const ownerPair = await fetch(`${ENGINE}/pair`, {
    method: "POST",
    headers: { Authorization: `Bearer ${OWNER_KEY}` },
  });
  const ownerToken = (await ownerPair.json()).token;
  const opened = await fetch(`${ENGINE}/research/fetch-url`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${ownerToken}` },
    body: JSON.stringify({ url: sourceUrl, max_bytes: 2000000 }),
  });
  assert.equal(opened.status, 200);
  const openedDoc = await opened.json();
  assert.equal(openedDoc.retrieval_status, "retrieved", openedDoc.error || "Cited document did not open");
  const openedText = `${openedDoc.title || ""} ${openedDoc.main_text || ""} ${(openedDoc.sections || []).map((s) => s.text || "").join(" ")}`;
  const needle = passage.replace(/\s+/g, " ").slice(0, 80);
  assert.ok(
    openedText.replace(/\s+/g, " ").includes(needle),
    "The cited passage must appear in the reopened document",
  );
  const resText = await page.locator(".research-panel").innerText();
  assert.ok(resText.includes("Answer"), "Distinct Answer section expected");
  assert.ok(resText.includes("Retrieved evidence"), "Distinct Retrieved evidence section expected");
  assert.ok(resText.includes("wikipedia.org"), "Live Wikipedia domain expected");
  await scan(page, "research-panel-live");
  await page.screenshot({ path: path.join(SCREENS_DIR, "research.png"), fullPage: true });

  const persistedFilter = await page.evaluate(() => sessionStorage.getItem("vayu.research.filters.v1") || "");
  assert.ok(persistedFilter.includes("wikipedia.org"), "Research domain filter must persist per session");
  console.log("  OK Live Wikipedia grounded research + persisted session filter");

  // XSS sanitization direct API check
  const ownerPairRes = await fetch(`${ENGINE}/pair`, {
    method: "POST",
    headers: { Authorization: `Bearer ${OWNER_KEY}` },
  });
  const ownerTok = (await ownerPairRes.json()).token;
  const xssRes = await fetch(`${ENGINE}/research/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${ownerTok}` },
    body: JSON.stringify({ query: "Safe", test_fixture: "xss" }),
  });
  const xssJson = JSON.stringify(await xssRes.json()).toLowerCase();
  assert.equal(xssJson.includes("<script>"), false);
  assert.equal(xssJson.includes("onerror="), false);
  console.log("  OK XSS sanitization check");

  // 5. Controlled slow-network test (AT-100): 600ms injected latency on /commands/stream
  await page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Ask" }).click();
  await page.route("**/commands/stream", async (route) => {
    await new Promise((r) => setTimeout(r, 600));
    await route.continue();
  });
  const timings = [];
  for (let i = 1; i <= 5; i++) {
    const start = Date.now();
    await page.getByLabel("Command", { exact: true }).fill(`calculate ${i} + ${i * 2}`);
    await page.getByRole("button", { name: "Send", exact: true }).click();
    await page.getByText(`${i} + ${i * 2} = ${i * 3}`).first().waitFor();
    timings.push(Date.now() - start);
  }
  await page.unroute("**/commands/stream");
  const sorted = [...timings].sort((a, b) => a - b);
  const p50 = sorted[Math.floor(sorted.length / 2)];
  const p95 = sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))];
  assert.ok(p50 >= 550, `Expected slow-network delay >= 550ms, got ${p50}ms`);
  console.log(`  OK AT-100 slow-network (600ms injected): samples=${sorted.join(",")}ms p50=${p50}ms p95=${p95}ms`);

  // Check zero page errors
  assert.equal(errors.length, 0, `page errors: ${errors.join(" | ")}`);
  console.log("SUPREME E2E OK");
} finally {
  await browser.close();
}
