// EXEC-256 verify. Edge client with notification permission denied. Stand-in engine. Not a native result.
import { chromium } from "playwright-core";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createServer } from "vite";
import { meta } from "./exec-256-impl.ts";

const ENGINE = "http://127.0.0.1:8420";
const CORS = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };
const profile = join(tmpdir(), "vayu-a2-exec256-profile");
rmSync(profile, { recursive: true, force: true });
mkdirSync(join(profile, "Default"), { recursive: true });
writeFileSync(join(profile, "Default", "Preferences"), JSON.stringify({ profile: { default_content_setting_values: { notifications: 2 } } }));
const task = {
  task_id: "done-256", session_id: "s", mode: "ask", plan_version: 1, origin_device: "desktop", active_device: "desktop",
  raw_input: "status check", normalized_input: "status check", status: "completed",
  summary: "Finished task remains visible in the app.", steps: [], block_category: "none", reversible_entry_ids: [],
  created_at: "2026-12-30T10:00:00Z",
};
const server = await createServer({ server: { host: "127.0.0.1", port: 0 }, logLevel: "error" });
await server.listen();
const context = await chromium.launchPersistentContext(profile, {
  executablePath: process.env.CHROME || "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  viewport: { width: 1280, height: 900 },
});
const page = context.pages()[0] || await context.newPage();
page.setDefaultTimeout(15000);
await page.route(`${ENGINE}/**`, async (route) => {
  const request = route.request();
  const path = new URL(request.url()).pathname;
  if (request.method() === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
  let body = {};
  if (path === "/pair") body = { token: "token-a" };
  else if (path === "/session/me") body = { account_id: "a", role: "owner", scopes: [], principal_id: "p", device_id: "d", reauth_fresh: true, reauth_expires_in: 300 };
  else if (path === "/tasks") body = [task];
  else if (path === "/capabilities") body = { modes: ["ask", "plan", "agent", "research"], tools: [], speech_languages: [] };
  else if (path === "/permissions") body = [];
  else if (path === "/security/status") body = { hard_blocks_enforced: ["payments"], allowed_research_hosts: [] };
  else if (path === "/memory") body = { preferences: [], contacts: [], projects: [], routines: [], memory_enabled: true };
  else if (path === "/commands/stream") {
    return route.fulfill({ status: 200, headers: { ...CORS, "content-type": "application/x-ndjson" }, body: JSON.stringify({ type: "final", task }) + "\n" });
  } else if (request.method() === "GET") body = [];
  await route.fulfill({ status: 200, headers: CORS, contentType: "application/json", body: JSON.stringify(body) + "\n" });
});
let outcome;
try {
  await page.goto(server.resolvedUrls.local[0]);
  const permission = await page.evaluate(() => Notification.permission);
  await page.getByLabel("Pairing key").fill("key-a");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation", { exact: true }).waitFor();
  const skip = page.getByRole("button", { name: "Skip onboarding" });
  if (await skip.isVisible()) await skip.click();
  await page.getByRole("textbox", { name: "Command", exact: true }).fill("status check");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByText("Finished task remains visible in the app.", { exact: true }).waitFor();
  const inApp = await page.getByText("Finished task remains visible in the app.", { exact: true }).count();
  await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Privacy", exact: true }).click();
  const privacy = (await page.locator("body").innerText()).split("\n").find((line) => /OS notification permission/i.test(line)) || "";
  const observed = { permission, inApp, privacy };
  outcome = permission === "denied" && inApp === 1 && /denied/i.test(privacy)
    ? { result: "PASS", expected: "In-app status still available", observed, note: "Edge browser client with notification permission denied. Not an installed notification result." }
    : { result: "FAILED", expected: "In-app status still available", observed };
} catch (error) {
  outcome = { result: "FAILED", expected: "In-app status still available", observed: String(error && error.message ? error.message : error) };
} finally {
  await context.close();
  await server.close();
}
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
