// Run against the disposable tester fixture on 127.0.0.1 only.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";

assert.ok(process.env.VAYU_TESTER_KEY);
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
});
try {
  const page = await browser.newPage({ timezoneId: "Asia/Kolkata" });
  page.on("pageerror", (e) => console.log(e.message));
  page.setDefaultTimeout(10000);
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).first().click();
  const draft = page.getByLabel("Command", { exact: true });
  const writes = [];
  page.on("response", (r) => {
    if (
      r.url().includes("/reminders") &&
      ["POST", "PATCH"].includes(r.request().method())
    )
      writes.push([r.request().method(), r.status()]);
  });
  const connect = async () => {
    await page.goto("http://127.0.0.1:8080");
    await page.getByLabel("Pairing key").fill(process.env.VAYU_TESTER_KEY);
    await click("Connect");
    await draft.waitFor();
  };
  await connect();
  console.log(
    "Browser zone",
    await page.evaluate(() => Intl.DateTimeFormat().resolvedOptions().timeZone),
  );
  for (const mode of ["Ask", "Plan"]) {
    await click(mode);
    await draft.fill("Remind me in 1 second to stretch");
    await click("Send");
    await page.getByText(/Preview only.*Asia\/(Kolkata|Calcutta)/).waitFor();
    await page.waitForTimeout(1200);
    assert.equal(await page.getByText(/Due now/).count(), 0);
    assert.equal(writes.length, 0);
    console.log(mode, "preview only, zero writes and no tab alarm");
  }
  await click("Agent");
  await click("Send");
  const card = page.locator(".reminders-card");
  await card.getByText(/Asia\/(Kolkata|Calcutta).*scheduled/).waitFor();
  await page.getByText(/Due now/).waitFor();
  assert.equal(await page.getByText(/Due now/).count(), 1);
  await click("Dismiss");
  await card.getByText(/completed/).waitFor();
  await draft.fill("Remind me in 5 minutes to walk");
  await click("Send");
  const row = card.locator(".setting-row").filter({ hasText: "walk" });
  await row.waitFor();
  const previous = await row.innerText();
  await click("Postpone 10 min");
  await page.waitForFunction(
    (old) =>
      ![...document.querySelectorAll(".reminders-card .setting-row")].some(
        (r) => r.innerText === old,
      ),
    previous,
  );
  await click("Cancel reminder");
  await row.getByText(/cancelled/).waitFor();
  await connect();
  console.log(
    "Browser zone",
    await page.evaluate(() => Intl.DateTimeFormat().resolvedOptions().timeZone),
  );
  await row.getByText(/cancelled/).waitFor();
  await card.getByText(/completed/).waitFor();
  assert.equal(await card.locator(".setting-row").count(), 2);
  assert.equal(await page.getByText(/Due now/).count(), 0);
  assert.deepEqual(writes, [
    ["POST", 200],
    ["PATCH", 200],
    ["POST", 200],
    ["PATCH", 200],
    ["PATCH", 200],
  ]);
  console.log(
    "Agent delivery once, dismissal, postpone, cancellation and re-pair persistence passed",
    writes,
  );
} finally {
  await browser.close();
}
