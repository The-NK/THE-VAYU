// Observe owner credential UI and one streamed command. Prints no secret.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";

const secret = `sk-lead-fixture-ui-${Date.now()}`;
const browser = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
});
const page = await browser.newPage();
page.setDefaultTimeout(20000);
try {
  await page.goto(process.env.CLIENT || "http://127.0.0.1:8080/");
  await page.getByLabel("Pairing key").fill(process.env.VAYU_PAIRING_KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation", { exact: false }).first().waitFor();

  const composer = page.getByRole("textbox").first();
  await composer.fill("calculate 3 + 5");
  await composer.press("Enter");
  await page.getByText("8", { exact: false }).first().waitFor();
  console.log("stream_or_command_showed_result=true");

  await page.getByRole("button", { name: "Settings", exact: true }).click();
  const ownerNav = page.getByRole("button", { name: "Owner AI Vault", exact: true });
  const ownerVisible = (await ownerNav.count()) > 0;
  console.log(`owner_nav_visible=${ownerVisible}`);
  if (process.env.EXPECT_OWNER === "0") {
    assert.equal(ownerVisible, false);
    console.log("non_owner_vault_hidden=true");
    console.log("lead_ui_observe_passed");
  } else {
    await ownerNav.click();
    await page.getByLabel("Owner AI Vault").waitFor();
    if (await page.getByLabel("Owner re-authentication key").count()) {
      await page.getByLabel("Owner re-authentication key").fill(process.env.VAYU_PAIRING_KEY);
      await page.getByRole("button", { name: "Re-authenticate", exact: true }).click();
      await page.getByText("Reauth fresh", { exact: false }).waitFor();
    }
    const secretInput = page.getByLabel("API secret value");
    console.log(`secret_input_type=${await secretInput.getAttribute("type")}`);
    await page.getByLabel("Vault provider", { exact: true }).selectOption("openai");
    await page.getByLabel("Credential label").fill("lead-ui-clear");
    await secretInput.fill(secret);
    await page.getByRole("button", { name: "Clear", exact: true }).click();
    assert.equal(await secretInput.inputValue(), "");
    const afterClear = await page.locator("body").innerText();
    assert.equal(afterClear.includes(secret), false);
    console.log("secret_cleared_after_clear=true");
    if (await page.getByLabel("Owner re-authentication key").count()) {
      await page.getByLabel("Owner re-authentication key").fill(process.env.VAYU_PAIRING_KEY);
      await page.getByRole("button", { name: "Re-authenticate", exact: true }).click();
      await page.getByText("Reauth fresh", { exact: false }).waitFor();
    }
    await page.getByLabel("Credential label").fill("lead-ui-clear");
    await secretInput.fill(secret);
    await page.getByRole("button", { name: "Save credential", exact: true }).click();
    await page.getByText("Credential saved securely", { exact: false }).waitFor();
    await page.locator("strong", { hasText: "lead-ui-clear" }).first().waitFor();
    assert.equal(await secretInput.inputValue(), "");
    const body = await page.locator("body").innerText();
    assert.equal(body.includes(secret), false);
    console.log("secret_cleared_after_save=true");
    console.log("secret_absent_from_page=true");
    console.log("lead_ui_observe_passed");
  }
} finally {
  await browser.close();
}
