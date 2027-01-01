// Stand-in UI checks for PC permission loss, stale jobs and secret redaction.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { createServer } from "vite";

const ENGINE = "http://127.0.0.1:8420";
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "*",
  "access-control-allow-methods": "*",
};

function gate() {
  let open;
  const wait = new Promise((done) => (open = done));
  return { wait, open };
}

const server = await createServer({
  server: { host: "127.0.0.1", port: 0 },
  logLevel: "error",
  optimizeDeps: {
    include: [
      "react",
      "react-dom",
      "react-dom/client",
      "react/jsx-dev-runtime",
      "react/jsx-runtime",
    ],
  },
});
await server.listen();
const origin = server.resolvedUrls.local[0];
for (let i = 0; i < 50; i++) {
  try {
    const warm = await fetch(origin);
    if (warm.ok) break;
  } catch {}
  await new Promise((done) => setTimeout(done, 100));
}
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
});

async function open() {
  const context = await browser.newContext();
  const page = await context.newPage();
  page.setDefaultTimeout(20000);
  const state = {
    account: "",
    calls: [],
    sent: [],
    hold: {},
    job: null,
    permitted: true,
    revoked: false,
  };
  page.on("dialog", (d) => d.accept());
  await page.addInitScript(() => {
    const callbacks = new Map();
    const listeners = new Map();
    let next = 1;
    window.isTauri = true;
    window.invoked = [];
    window.pcStatus = {
      pc_id: "a".repeat(32),
      enabled: true,
      supported: true,
      orb_visible: true,
      orb_on_top: true,
      open_key: "",
      stop_key: "",
      open_keys: [],
      stop_keys: [],
      key_errors: [],
    };
    window.__TAURI_EVENT_PLUGIN_INTERNALS__ = { unregisterListener: (_, id) => listeners.delete(id) };
    window.__TAURI_INTERNALS__ = {
      transformCallback: (fn) => (callbacks.set(next, fn), next++),
      unregisterCallback: (id) => callbacks.delete(id),
      invoke: async (name, args) => {
        if (name === "plugin:event|listen") return listeners.set(next, args), next++;
        if (name.startsWith("plugin:event|")) return;
        window.invoked.push(name);
        (window.args ??= []).push([name, args]);
        if (name === "pc_run") return window.report ?? { outcome: "done", detail: "ran" };
        if (name === "session_load") return null;
        if (name === "session_save" || name === "session_clear" || name === "pc_stop" || name === "tray_locale") return;
        if (name === "pc_enable") {
          window.pcStatus = { ...window.pcStatus, enabled: args.enabled };
          return window.pcStatus;
        }
        return { ...window.pcStatus, enabled: false };
      },
    };
    window.fire = (event, payload) =>
      [...listeners].forEach(([id, l]) => l.event === event && callbacks.get(l.handler)?.({ event, id, payload }));
  });
  await page.route(`${ENGINE}/**`, async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const method = request.method();
    if (method === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
    state.calls.push(`${method} ${path}`);
    let status = 200;
    let body = {};
    if (path === "/pair") {
      state.account = request.headers().authorization.replace("Bearer key-", "");
      body = { token: `token-${state.account}` };
    } else if (path === "/session/me") body = { account_id: state.account, role: "owner", scopes: [] };
    else if (path === "/tasks")
      body = [{
        task_id: `${state.account}-task`,
        session_id: "s",
        account_id: state.account,
        mode: "agent",
        origin_device: "desktop",
        active_device: "desktop",
        raw_input: `${state.account}-only`,
        normalized_input: `${state.account}-only`,
        status: "completed",
        summary: `${state.account}-only`,
        steps: [],
        block_category: "none",
        reversible_entry_ids: [],
        created_at: "2026-12-30T10:00:00Z",
      }];
    else if (path === "/desktop/poll") {
      body = { job: state.job, stop: false, permitted: state.permitted };
      state.job = null;
    } else if (/^\/desktop\/jobs\/.+\/result$/.test(path)) {
      state.sent.push(["result", request.headers().authorization, request.postDataJSON()]);
      body = { recorded: true };
    } else if (["/reminders", "/permissions", "/audit", "/devices", "/capabilities"].includes(path))
      body = path === "/capabilities" ? { modes: [], tools: [], speech_languages: [] } : [];
    if (state.revoked) [status, body] = [401, { detail: "Unauthorized" }];
    const gateWait = state.hold[path];
    if (gateWait) {
      delete state.hold[path];
      await gateWait;
    }
    await route.fulfill({
      status,
      headers: CORS,
      contentType: "application/json",
      body: JSON.stringify(body),
    }).catch(() => {});
  });
  await page.goto(origin, { waitUntil: "domcontentloaded" });
  const signIn = async (account) => {
    await page.getByLabel("Pairing key").fill(`key-${account}`);
    await page.getByRole("button", { name: "Connect" }).click();
    await page.getByLabel("Disconnect").waitFor();
  };
  const enablePc = async () => {
    await page.evaluate(() => window.fire("pc-status", window.pcStatus));
    await page.waitForTimeout(150);
  };
  return { context, page, state, signIn, enablePc };
}

const cases = {
  async "pairing key is not left on the page after connect"() {
    const t = await open();
    await t.page.getByLabel("Pairing key").fill("key-a");
    await t.page.getByRole("button", { name: "Connect" }).click();
    await t.page.getByLabel("Disconnect").waitFor();
    assert.equal(await t.page.getByLabel("Pairing key").count(), 0);
    assert.doesNotMatch(await t.page.locator("body").innerText(), /key-a/);
    await t.context.close();
  },

  async "a late PC job from the previous account is not reported to the next one"() {
    const t = await open();
    await t.signIn("a");
    const slow = gate();
    t.state.hold["/desktop/poll"] = slow.wait;
    t.state.job = { job_id: "late-a", step_id: "s", action: "desktop_look", params: {}, age_ms: 10 };
    await t.enablePc();
    await t.page.getByLabel("Disconnect").click();
    await t.page.getByLabel("Pairing key").waitFor();
    await t.signIn("b");
    slow.open();
    await t.page.waitForTimeout(300);
    assert.equal(
      t.state.sent.filter((row) => row[1] === "Bearer token-b").length,
      0,
    );
    assert(!(await t.page.evaluate(() => window.invoked)).includes("pc_run"));
    await t.context.close();
  },

  async "revoking PC permission stops native work"() {
    const t = await open();
    await t.signIn("a");
    await t.enablePc();
    t.state.permitted = false;
    await t.page.evaluate(() => window.fire("pc-tick"));
    await t.page.waitForTimeout(250);
    assert((await t.page.evaluate(() => window.invoked)).includes("pc_stop"));
    await t.page.getByText("Grant PC control in Permissions first.").waitFor();
    await t.context.close();
  },

  async "switching accounts does not keep the previous account history"() {
    const t = await open();
    await t.signIn("a");
    await t.page.getByRole("heading", { name: "a-only" }).waitFor();
    await t.page.getByLabel("Disconnect").click();
    await t.page.getByLabel("Pairing key").waitFor();
    await t.signIn("b");
    await t.page.getByRole("heading", { name: "b-only" }).waitFor();
    assert.doesNotMatch(await t.page.locator("body").innerText(), /a-only/);
    await t.context.close();
  },

  async "presentation mode hides the private task preview"() {
    const t = await open();
    await t.signIn("a");
    await t.page.getByRole("heading", { name: "a-only" }).waitFor();
    await t.page.evaluate(() =>
      window.fire("pc-status", { ...window.pcStatus, presentation_mode: true }),
    );
    await t.page.getByText("Presentation mode is on, so task history stays masked.").waitFor();
    assert.equal(await t.page.getByRole("heading", { name: "a-only" }).count(), 0);
    await t.page.evaluate(() =>
      window.fire("pc-status", { ...window.pcStatus, presentation_mode: false }),
    );
    await t.page.getByRole("heading", { name: "a-only" }).waitFor();
    await t.context.close();
  },
};

let failed = 0;
try {
  for (const [name, run] of Object.entries(cases)) {
    try {
      await run();
      console.log("ok  ", name);
    } catch (e) {
      failed++;
      console.log("FAIL", name, "\n     ", String(e.message).split("\n").slice(0, 4).join(" "));
    }
  }
} finally {
  await browser.close();
  await server.close();
}
process.exit(failed ? 1 : 0);
