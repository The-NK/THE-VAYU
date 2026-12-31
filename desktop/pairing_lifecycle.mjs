import assert from "node:assert/strict";
import { chromium } from "playwright-core";

// Use only the synthetic tester account in a disposable, local engine.
assert.ok(process.env.VAYU_TESTER_KEY);
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
});
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(10000);
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).first().click();
  await page.goto("http://127.0.0.1:8080");
  await page.getByLabel("Pairing key").fill(process.env.VAYU_TESTER_KEY);
  const paired = page.waitForRequest(
    (r) => r.url().endsWith("/pair") && r.method() === "POST",
  );
  await click("Connect");
  assert.equal((await paired).headers()["x-vayu-client-version"], "0.4.0");
  assert.equal(await page.getByLabel("Pairing key").count(), 0);
  assert.equal(
    (await page.locator("body").innerText()).includes(process.env.VAYU_TESTER_KEY),
    false,
  );
  await click("Settings");
  await click("Tools & devices");
  await click("Create pairing challenge");
  const code = page.locator(".review-box code.mono");
  await code.waitFor();
  assert.equal(
    await page.locator(".review-box code").first().textContent(),
    "tester",
  );
  const data = {
    code: await code.textContent(),
    account_id: "tester",
    platform: "android",
    device_name: "Synthetic Android",
  };
  const redeem = () =>
    page.request.post("http://127.0.0.1:8420/pairing/redeem", {
      data,
      headers: { "X-Vayu-Client-Version": "0.4.0" },
    });
  assert.equal((await redeem()).status(), 200);
  assert.equal((await redeem()).status(), 409);
  await click("Hide code");
  await code.waitFor({ state: "detached" });
  await click("Create pairing challenge");
  await code.waitFor();
  await click("General");
  await code.waitFor({ state: "detached" });
  await click("Tools & devices");
  assert.equal(await code.count(), 0);
  console.log(
    "Chromium tester session, version header, account ID, API redemption, replay denial, hide and navigation cleanup passed",
  );
} finally {
  await browser.close();
}
