// WQ-470 verify. Stand-in accounts on the Edge dev client. Not an installed restart result.
import { chromium } from "playwright-core";
import { createServer } from "vite";
import { meta } from "./wq-470-impl.ts";

const ENGINE = "http://127.0.0.1:8420";
const CORS = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };
let account = "acct-a";
const server = await createServer({ server: { host: "127.0.0.1", port: 0 }, logLevel: "error" });
await server.listen();
const browser = await chromium.launch({ executablePath: process.env.CHROME || "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" });
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
page.setDefaultTimeout(15000);
page.on("dialog", (dialog) => dialog.accept());
await page.route(`${ENGINE}/**`, async (route) => {
  const request = route.request();
  const path = new URL(request.url()).pathname;
  if (request.method() === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
  let body = {};
  if (path === "/pair") body = { token: `token-${account}` };
  else if (path === "/session/me") body = { account_id: account, role: "owner", scopes: [], principal_id: "p", device_id: "d", reauth_fresh: true, reauth_expires_in: 300 };
  else if (path === "/tasks") body = [];
  else if (path === "/capabilities") body = { modes: ["ask", "plan", "agent", "research"], tools: [], speech_languages: [] };
  else if (path === "/permissions") body = [];
  else if (path === "/security/status") body = { hard_blocks_enforced: ["payments"], allowed_research_hosts: [] };
  else if (path === "/memory") body = { preferences: [], contacts: [], projects: [], routines: [], memory_enabled: true };
  else if (request.method() === "GET") body = [];
  await route.fulfill({ status: 200, headers: CORS, contentType: "application/json", body: JSON.stringify(body) + "\n" });
});
async function signIn() {
  await page.getByLabel("Pairing key").fill("key-a");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation", { exact: true }).waitFor();
  const skip = page.getByRole("button", { name: "Skip onboarding" });
  if (await skip.isVisible()) await skip.click();
}
async function appearance() {
  await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Appearance", exact: true }).click();
  return {
    scale: await page.getByLabel("Text scale").inputValue(),
    motion: await page.getByLabel("Reduced motion").isChecked(),
    contrast: await page.getByLabel("High contrast").isChecked(),
  };
}
let outcome;
try {
  await page.goto(server.resolvedUrls.local[0]);
  await signIn();
  const defaults = await appearance();
  await page.getByLabel("Text scale").selectOption("130");
  await page.getByLabel("Reduced motion").check();
  await page.getByLabel("High contrast").check();
  await page.reload();
  if (await page.getByLabel("Pairing key").isVisible()) await signIn();
  const reloadA = await appearance();
  await page.getByRole("button", { name: "Disconnect", exact: true }).click();
  await page.getByLabel("Pairing key").waitFor();
  account = "acct-b";
  await signIn();
  const accountB = await appearance();
  const persistedA = reloadA.scale === "130" && reloadA.motion === true && reloadA.contrast === true;
  const isolatedB = accountB.scale === defaults.scale && accountB.motion === defaults.motion && accountB.contrast === defaults.contrast;
  const observed = { defaults, reloadA, accountB };
  outcome = persistedA && isolatedB
    ? { result: "PASS", expected: "User preferences persist per account with safe defaults", observed, note: "Edge dev client reload. Not an installed restart." }
    : { result: "FAILED", expected: "User preferences persist per account with safe defaults", observed, note: "Edge dev client. Account B did not start from safe defaults after account A preferences were saved." };
} catch (error) {
  outcome = { result: "FAILED", expected: "User preferences persist per account with safe defaults", observed: String(error && error.message ? error.message : error) };
} finally {
  await browser.close();
  await server.close();
}
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
