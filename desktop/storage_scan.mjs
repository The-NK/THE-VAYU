// Inspect browser storage after an owner credential is saved. Prints no secret.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";

const secret = "sk-support-fixture-storage-4419";
const browser = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
});
const page = await browser.newPage();
page.setDefaultTimeout(15000);
try {
  await page.goto(process.env.CLIENT || "http://127.0.0.1:8080/");
  await page.getByLabel("Pairing key").fill(process.env.VAYU_PAIRING_KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation", { exact: false }).first().waitFor();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Owner AI Vault", exact: true }).click();
  const vault = page.getByLabel("Owner AI Vault");
  await vault.waitFor();
  if (await page.getByLabel("Owner re-authentication key").count()) {
    await page.getByLabel("Owner re-authentication key").fill(process.env.VAYU_PAIRING_KEY);
    await page.getByRole("button", { name: "Re-authenticate", exact: true }).click();
    await page.getByText("Reauth fresh", { exact: false }).waitFor();
  }
  await page.getByLabel("Vault provider", { exact: true }).selectOption("openai");
  await page.getByLabel("Credential label").fill("storage-scan");
  await page.getByLabel("API secret value").fill(secret);
  await page.getByRole("button", { name: "Save credential", exact: true }).click();
  await page.locator("strong", { hasText: "storage-scan" }).first().waitFor();
  const stored = await page.evaluate(() => ({
    local: { ...localStorage },
    session: { ...sessionStorage },
  }));
  const blob = JSON.stringify(stored);
  assert.equal(blob.includes(secret), false);
  assert.equal(await page.getByLabel("API secret value").inputValue(), "");
  const body = await page.locator("body").innerText();
  assert.equal(body.includes(secret), false);
  console.log("client_storage_scan_passed");
} finally {
  await browser.close();
}
