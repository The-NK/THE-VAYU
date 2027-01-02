// EXEC-191 verify. Run from desktop. Stand-in client only. Not a native or device result.
import { chromium } from "playwright-core";
import { createServer } from "vite";
import { meta, run } from "./exec-191-impl.ts";

const ENGINE = "http://127.0.0.1:8420";
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "*",
  "access-control-allow-methods": "*",
};
const EDGE =
  process.env.CHROME ||
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";

const state = { account: "", permissions: [], tasks: [], holdStream: null, sent: [], calls: [] };
const server = await createServer({ server: { host: "127.0.0.1", port: 0 }, logLevel: "error" });
await server.listen();
const browser = await chromium.launch({ executablePath: EDGE });
const context = await browser.newContext({ viewport: { width: 1400, height: 940 } });
const page = await context.newPage();
page.setDefaultTimeout(12000);
page.on("dialog", (dialog) => dialog.accept());
const errors = [];
page.on("pageerror", (error) => errors.push(String(error)));
await page.addInitScript(() => {
  class FakeRec {
    start() {
      window.__recStarted = (window.__recStarted || 0) + 1;
      window.__rec = this;
    }
    abort() {
      this.onend?.();
    }
    stop() {
      this.onend?.();
    }
  }
  window.SpeechRecognition = FakeRec;
  window.webkitSpeechRecognition = FakeRec;
});
await page.route(`${ENGINE}/**`, async (route) => {
  const request = route.request();
  const path = new URL(request.url()).pathname;
  const method = request.method();
  if (method === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
  let body = {};
    state.calls = state.calls || [];
    state.calls.push(method + " " + path);
  if (path === "/pair") {
    state.account = "a";
    body = { token: "token-a" };
  } else if (path === "/session/me") {
    body = {
      account_id: state.account || "a",
      role: "owner",
      scopes: [],
      principal_id: "p",
      device_id: "d",
      reauth_fresh: true,
      reauth_expires_in: 300,
    };
  } else if (path === "/pairing" && method === "DELETE") {
    body = { revoked: true };
  } else if (path === "/tasks") body = state.tasks;
  else if (path === "/commands/stream") {
    const sent = request.postData() ? request.postDataJSON() : {};
    state.sent.push(sent);
    if (state.holdStream) await state.holdStream;
    body = {
      task: {
        task_id: "reply",
        session_id: "s",
        mode: sent.mode || "agent",
        plan_version: 1,
        origin_device: "desktop",
        active_device: "desktop",
        raw_input: sent.text || "",
        normalized_input: sent.text || "",
        status: "completed",
        summary: "Stand-in reply.",
        steps: [],
        block_category: "none",
        reversible_entry_ids: [],
        created_at: "2026-12-30T10:00:00Z",
      },
      engine: 1,
    };
  } else if (path === "/capabilities") {
    body = { modes: ["ask", "plan", "agent", "research"], tools: [], speech_languages: [] };
  } else if (path === "/providers/status") body = { active_provider: "stand-in", active_model: "fixture", checked_at: "2026-12-30T10:00:00Z", in_cooldown: false, cooldown_remaining_seconds: 0, latency: { samples: 1, p50_ms: 1, p95_ms: 1 }, providers: [{ id: "stand-in", label: "Stand-in provider", model: "fixture", configured: true, status: "ready" }] };
  else if (path === "/models") body = [];
  else if (path === "/permissions") body = state.permissions;
  else if (method === "PATCH" && path.startsWith("/permissions/")) {
    const id = decodeURIComponent(path.split("/")[2]);
    const sent = request.postDataJSON();
    state.permissions = state.permissions.map((permission) =>
      permission.permission_id === id ? { ...permission, granted: sent.granted } : permission,
    );
    body = state.permissions.find((permission) => permission.permission_id === id) || {};
  } else if (path === "/security/status") {
    body = { hard_blocks_enforced: ["payments"], allowed_research_hosts: [] };
  } else if (path === "/devices") body = [];
  else if (path === "/memory") {
    body = { preferences: [], contacts: [], projects: [], routines: [], memory_enabled: true };
  } else if (path === "/reminders") body = [];
  else if (path === "/audit") body = [];
  else if (path === "/desktop/poll") body = { job: null, stop: false, permitted: false };
  else if (path.endsWith("/cancel")) {
    body = { ...(state.tasks[0] || {}), status: "cancelled" };
    state.tasks = [body];
  } else if (path.endsWith("/confirm")) {
    const sent = request.postData() ? request.postDataJSON() : {};
    state.confirms = [...(state.confirms || []), sent];
    body = { ...(state.tasks[0] || {}), status: sent.approved ? "executing" : "cancelled" };
    state.tasks = [body];
  } else if (method === "GET") body = [];
  await route.fulfill({
    status: 200,
    headers: CORS,
    contentType: path === "/commands/stream" ? "application/x-ndjson" : "application/json",
    body: JSON.stringify(body) + "\n",
  });
});
await page.route("**/english.tar.gz", (route) => route.fulfill({ status: 404, body: "missing" }));
await page.goto(server.resolvedUrls.local[0]);

const signIn = async () => {
  await page.getByLabel("Pairing key").fill("key-a");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation", { exact: true }).waitFor();
  const skip = page.getByRole("button", { name: "Skip onboarding" });
  if (await skip.isVisible()) await skip.click();
};

let outcome;
try {
  outcome = await run({ page, state, signIn, context, errors, windowsHighContrast: process.env.VAYU_WINDOWS_HIGH_CONTRAST === "1" });
} catch (error) {
  outcome = { result: "FAILED", observed: String(error && error.message ? error.message : error) };
} finally {
  await context.close();
  await browser.close();
  await server.close();
}
outcome.pageErrors = errors;
console.log(
  JSON.stringify({
    id: meta.id,
    title: meta.title,
    sourceLines: meta.sourceLines,
    sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d",
    ...outcome,
  }),
);
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
