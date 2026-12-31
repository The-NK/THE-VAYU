// Run from desktop. Checks what the floating control is told after sign-in, sign-out and late replies.
// The engine and the Windows bridge are stand-ins, so this proves client logic only.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { createServer } from "vite";

const ENGINE = "http://127.0.0.1:8420";
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "*",
  "access-control-allow-methods": "*",
};

const task = (id, status, extra = {}) => ({
  task_id: id,
  session_id: "s",
  mode: "agent",
  plan_version: 1,
  origin_device: "desktop",
  active_device: "desktop",
  raw_input: id,
  normalized_input: id,
  status,
  summary: `summary of ${id}`,
  steps: [],
  block_category: "none",
  reversible_entry_ids: [],
  created_at: "2026-12-30T10:00:00Z",
  ...extra,
});
const review = (id, minutes = 5) =>
  task(id, "awaiting_confirmation", {
    approval_id: `apr_${id}`,
    approval_digest: "d",
    approval_expires_at: new Date(Date.now() + minutes * 60000).toISOString(),
  });

/** Answers requests from `state`. A path in `state.hold` waits until it is released. */
function fakeEngine(state) {
  return async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const method = request.method();
    if (method === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
    state.calls.push(`${method} ${path}`);
    let body = {};
    if (path === "/pair") {
      state.account = request.headers().authorization.replace("Bearer key-", "");
      body = { token: `token-${state.account}` };
    } else if (path === "/tasks") body = state.tasks[state.account] ?? [];
    else if (path === "/commands/stream") body = { task: state.next(), engine: 1 };
    else if (path === "/capabilities") body = { modes: [], tools: [], speech_languages: [] };
    else if (path === "/desktop/poll") {
      body = { job: state.job ?? null, stop: false, permitted: true };
      state.job = null;
    }
    else if (["/reminders", "/permissions", "/audit", "/devices"].includes(path)) body = [];
    else if (path === "/session/me") body = { account_id: state.account, role: "owner", scopes: [] };
    else if (path.endsWith("/cancel")) body = task(path.split("/")[2], "cancelled");
    let status = 200;
    if (path === "/tasks" && state.reply) ({ status, body } = state.reply);
    if (state.revoked) [status, body] = [401, { detail: "Unauthorized" }];
    const text = JSON.stringify(body) + "\n";
    const gate = state.hold[path];
    if (gate) {
      delete state.hold[path];
      await gate;
    }
    await route.fulfill({ status, headers: CORS, contentType: "application/json", body: text }).catch(() => {});
  };
}

function gate() {
  let open;
  const wait = new Promise((done) => (open = done));
  return { wait, open };
}

const server = await createServer({ server: { host: "127.0.0.1", port: 0 }, logLevel: "error" });
await server.listen();
const browser = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/chromium" });

async function open(tasks) {
  const context = await browser.newContext();
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  const state = { tasks, account: "", calls: [], hold: {}, next: () => task("new", "completed") };
  page.on("dialog", (d) => d.accept());
  await page.clock.install();
  await page.addInitScript(() => {
    const callbacks = new Map();
    const listeners = new Map();
    let next = 1;
    window.isTauri = true;
    window.views = [];
    window.pcStatus = {
      enabled: true, supported: true, orb_visible: true, orb_on_top: true, open_key: "", stop_key: "",
      open_keys: [], stop_keys: [], key_errors: [],
    };
    window.invoked = [];
    window.listenerCount = () => listeners.size;
    window.fire = (event, payload) =>
      [...listeners].forEach(([id, l]) => l.event === event && callbacks.get(l.handler)?.({ event, id, payload }));
    window.__TAURI_EVENT_PLUGIN_INTERNALS__ = { unregisterListener: (_, id) => listeners.delete(id) };
    window.__TAURI_INTERNALS__ = {
      transformCallback: (fn) => (callbacks.set(next, fn), next++),
      unregisterCallback: (id) => callbacks.delete(id),
      invoke: async (name, args) => {
        if (name === "plugin:event|listen") return listeners.set(next, args), next++;
        if (name === "plugin:event|emit_to" && args.event === "orb-view") return void window.views.push(args.payload);
        if (name.startsWith("plugin:event|")) return;
        window.invoked.push(name);
        return {
          ...window.pcStatus, enabled: false,
        };
      },
    };
  });
  await page.route(`${ENGINE}/**`, fakeEngine(state));
  await page.goto(server.resolvedUrls.local[0]);
  const view = () => page.evaluate(() => window.views.at(-1));
  const until = async (what, test) => {
    for (let i = 0; i < 100; i++) {
      const now = await view();
      if (now && test(now)) return now;
      await page.waitForTimeout(30);
    }
    assert.fail(`${what}: ${JSON.stringify(await view())}`);
  };
  const signIn = async (account) => {
    await page.getByLabel("Pairing key").fill(`key-${account}`);
    await page.getByRole("button", { name: "Connect" }).click();
    await page.getByText("Conversation", { exact: true }).waitFor();
    await page.waitForTimeout(150);
  };
  const signOut = () => page.getByLabel("Disconnect").click();
  const enablePc = async () => {
    await page.evaluate(() => window.fire("pc-status", window.pcStatus));
    await page.waitForTimeout(150);
  };
  const act = (action) =>
    page.evaluate((a) => window.fire("orb-action", { session: window.views.at(-1).session, ...a }), action);
  return { context, page, state, view, until, signIn, signOut, enablePc, act };
}

const cases = {
  async "an old failure or success is history, not the current state"() {
    for (const status of ["failed", "blocked", "completed", "uncertain"]) {
      const t = await open({ a: [task("old", status)] });
      await t.signIn("a");
      const view = await t.view();
      assert.equal(view.state, "idle", `${status} came back as ${view.state}`);
      assert.doesNotMatch(view.text, /old/);
      await t.page.getByRole("heading", { name: "old" }).waitFor();
      await t.context.close();
    }
  },

  async "a new failure shows once and stays dismissed"() {
    const t = await open({ a: [task("old", "completed")] });
    await t.signIn("a");
    t.state.next = () => task("new", "failed");
    await t.act({ type: "send", text: "open notepad" });
    await t.until("new failure", (v) => v.state === "error" && /new/.test(v.text));
    t.state.tasks.a = [task("new", "failed"), task("old", "completed")];
    await t.act({ type: "seen" });
    await t.until("dismissed", (v) => v.state === "idle" && !/new/.test(v.text));
    await t.page.getByLabel("Refresh").click();
    await t.page.waitForTimeout(200);
    assert.equal((await t.view()).state, "idle");
    await t.context.close();
  },

  async "history that arrives late does not hide a live result"() {
    const t = await open({ a: [] });
    const slow = gate();
    t.state.hold["/tasks"] = slow.wait;
    await t.page.getByLabel("Pairing key").fill("key-a");
    await t.page.getByRole("button", { name: "Connect" }).click();
    await t.page.waitForTimeout(150);
    slow.open();
    await t.page.waitForTimeout(150);
    t.state.next = () => task("running", "executing");
    await t.act({ type: "send", text: "open notepad" });
    await t.until("running", (v) => v.state === "executing");
    t.state.tasks.a = [task("running", "failed"), task("old", "failed")];
    await t.until("its own failure", (v) => v.state === "error" && /running/.test(v.text));
    await t.context.close();
  },

  async "Stop reaches the running task when a newer row is on top"() {
    const t = await open({ a: [task("newer", "completed"), task("running", "executing")] });
    await t.signIn("a");
    await t.until("running", (v) => v.state === "executing");
    await t.act({ type: "stop" });
    await t.page.waitForTimeout(200);
    assert(t.state.calls.includes("POST /tasks/running/cancel"), t.state.calls.join());
    await t.context.close();
  },

  async "a waiting request stays reachable under a newer row"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    t.state.tasks.a = [task("newer", "completed"), review("waiting")];
    await t.page.getByLabel("Refresh").click();
    const view = await t.until("review", (v) => v.approval && !v.busy);
    assert.equal(view.approval.id, "apr_waiting");
    assert.equal(view.state, "awaiting_approval");
    await t.context.close();
  },

  async "a request left from an earlier sign-in is not read out"() {
    const t = await open({ a: [review("private")] });
    await t.signIn("a");
    const view = await t.view();
    assert.equal(view.state, "awaiting_approval");
    assert.equal(view.approval, null);
    assert.doesNotMatch(view.text, /private/);
    await t.context.close();

    const late = await open({ a: [review("expired", -1)] });
    await late.signIn("a");
    assert.equal((await late.view()).state, "idle");
    await late.context.close();
  },

  async "work left over from an ended session changes nothing in the next one"() {
    const t = await open({ a: [task("alpha-secret", "failed")], b: [task("beta", "completed")] });
    await t.signIn("a");
    for (const [status, body] of [[200, null], [401, { detail: "Unauthorized" }]]) {
      const slow = gate();
      t.state.hold["/tasks"] = slow.wait;
      t.state.reply = status === 200 ? null : { status, body };
      await t.page.getByLabel("Refresh").click();
      await t.page.waitForTimeout(100);
      // The hour runs out while that refresh is still unanswered.
      await t.page.clock.fastForward(3600001);
      await t.page.getByText("Session expired. Pair again.").waitFor();
      t.state.reply = null;
      await t.signIn("b");
      slow.open();
      await t.page.waitForTimeout(200);
      await t.page.getByRole("heading", { name: "beta" }).waitFor();
      assert.doesNotMatch(await t.page.locator("body").innerText(), /alpha-secret|Pair again/);
      assert.doesNotMatch(JSON.stringify(await t.view()), /alpha-secret/);
    }
    await t.context.close();
  },

  async "a job that arrives after sign-out is not run"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const slow = gate();
    t.state.hold["/desktop/poll"] = slow.wait;
    t.state.job = { job_id: "late", action: "desktop_open", params: {} };
    await t.enablePc();
    assert(t.state.calls.includes("POST /desktop/poll"));
    await t.signOut();
    await t.page.getByLabel("Pairing key").waitFor();
    slow.open();
    await t.page.waitForTimeout(300);
    assert(!(await t.page.evaluate(() => window.invoked)).includes("pc_run"));
    await t.context.close();
  },

  async "a revoked PC signs itself out"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.enablePc();
    t.state.revoked = true;
    await t.page.evaluate(() => window.fire("pc-tick"));
    await t.page.getByLabel("Pairing key").waitFor();
    await t.context.close();
  },

  async "Enter that accepts typed text from an input method does not send"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const box = t.page.getByLabel("Command", { exact: true });
    await box.fill("నోట్‌ప్యాడ్ తెరువు");
    const press = (init) =>
      box.evaluate(
        (el, i) => el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true, ...i })),
        init,
      );
    const sent = () => t.state.calls.filter((c) => c === "POST /commands/stream").length;
    for (const init of [{ isComposing: true }, { keyCode: 229 }, { repeat: true }, { shiftKey: true }]) {
      await press(init);
      await t.page.waitForTimeout(60);
      assert.equal(sent(), 0, JSON.stringify(init));
    }
    await press({});
    await t.page.waitForTimeout(150);
    assert.equal(sent(), 1);
    await t.context.close();
  },

  async "repeated sign-ins leave no listeners behind"() {
    const t = await open({ a: [], b: [] });
    await t.signIn("a");
    const before = await t.page.evaluate(() => window.listenerCount());
    for (let i = 0; i < 50; i++) {
      await t.signOut();
      await t.page.getByLabel("Pairing key").fill(`key-${i % 2 ? "a" : "b"}`);
      await t.page.getByRole("button", { name: "Connect" }).click();
      await t.page.getByLabel("Disconnect").waitFor();
      await t.page.waitForFunction(() => !document.querySelector('[aria-label="Disconnect"]').disabled);
    }
    assert.equal(await t.page.evaluate(() => window.listenerCount()), before);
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
      console.log("FAIL", name, "\n     ", String(e.message).split("\n").slice(0, 3).join(" "));
    }
  }
} finally {
  await browser.close();
  await server.close();
}
process.exit(failed ? 1 : 0);
