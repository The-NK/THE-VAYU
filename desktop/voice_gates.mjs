// Run from desktop. Stand-in Edge checks for desktop voice gates. No real microphone.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { createServer } from "vite";

const EDGE =
  process.env.CHROME ||
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const ENGINE = "http://127.0.0.1:8420";
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "*",
  "access-control-allow-methods": "*",
};

const server = await createServer({
  server: { host: "127.0.0.1", port: 5196, strictPort: true },
  logLevel: "error",
});
await server.listen();
const origin = server.resolvedUrls.local[0];
const browser = await chromium.launch({
  executablePath: EDGE,
  headless: true,
  args: ["--autoplay-policy=no-user-gesture-required"],
});

async function stubEngine(page, extra = {}) {
  await page.route(ENGINE + "/**", async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    if (req.method() === "OPTIONS")
      return route.fulfill({ status: 204, headers: CORS });
    let body = {};
    if (path === "/pair") body = { token: "token-a" };
    else if (path === "/capabilities")
      body = { modes: [], tools: [], speech_languages: extra.speech || [] };
    else if (path === "/permissions")
      body = extra.permissions ?? [
        {
          permission_id: "voice.microphone",
          title: "Microphone",
          description: "",
          scope: "",
          granted: true,
        },
      ];
    else if (path === "/session/me")
      body = { account_id: "a", role: "owner", scopes: [] };
    else if (["/tasks", "/reminders", "/audit", "/devices"].includes(path)) body = [];
    else if (path === "/memory")
      body = {
        preferences: [],
        contacts: [],
        projects: [],
        routines: [],
        memory_enabled: true,
      };
    else if (path === "/voice/transcribe") {
      extra.uploads = (extra.uploads || 0) + 1;
      if (extra.holdTranscribe) await extra.holdTranscribe;
      body = { text: extra.transcript || "engine speech" };
    } else if (path === "/pairing" && req.method() === "DELETE") body = { ok: true };
    await route.fulfill({
      status: 200,
      headers: CORS,
      contentType: "application/json",
      body: JSON.stringify(body) + "\n",
    });
  });
}

async function installSpeech(page, { muted = false, noGum = false, deny = false } = {}) {
  await page.addInitScript(
    ({ muted, noGum, deny }) => {
      class FakeRec {
        lang = "en-US";
        interimResults = true;
        onend = () => {};
        onerror = () => {};
        onresult = () => {};
        start() {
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
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      window.__tracks = [];
      if (noGum) {
        Object.defineProperty(navigator, "mediaDevices", {
          configurable: true,
          value: undefined,
        });
      } else if (deny) {
        navigator.mediaDevices.getUserMedia = async () => {
          throw new DOMException("denied", "NotAllowedError");
        };
      } else {
        navigator.mediaDevices.getUserMedia = async () => {
          const stream = dest.stream.clone();
          stream.getAudioTracks().forEach((t) => window.__tracks.push(t));
          return stream;
        };
      }
      localStorage.setItem(
        "vayu.settings.v1",
        JSON.stringify({
          version: 1,
          onboardingCompleted: true,
          micMuted: muted,
        }),
      );
    },
    { muted, noGum, deny },
  );
}

async function pair(page) {
  await page.goto(origin);
  await page.getByLabel("Pairing key").fill("key-a");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByLabel("Command", { exact: true }).waitFor();
}

const context = await browser.newContext({ permissions: ["microphone"] });
const passed = [];

try {
  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { muted: true });
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("keep this typed draft");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.equal(await page.getByLabel("Command", { exact: true }).inputValue(), "keep this typed draft");
    assert.match(await page.getByRole("alert").innerText(), /muted/i);
    passed.push("muted dictate keeps typed draft");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { noGum: true });
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("typed because no mic api");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed because no mic api",
    );
    assert.match(await page.getByRole("alert").innerText(), /keyboard|type/i);
    passed.push("missing microphone API keeps typed draft");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { deny: true });
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("typed before denial");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /denied/i);
    assert.equal(await page.locator("canvas").count(), 0);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed before denial",
    );
    await page.getByLabel("Command", { exact: true }).fill("Write note typed fallback");
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "Write note typed fallback",
    );
    passed.push("denial keeps typed fallback");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => {
      if (/Replace the current draft/i.test(d.message())) void d.accept();
      else void d.dismiss();
    });
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("keep after decline");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.waitForTimeout(400);
    assert.equal(await page.evaluate(() => window.__tracks.length), 0);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "keep after decline",
    );
    passed.push("declined cloud recording keeps typed draft");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, {
      permissions: [
        {
          permission_id: "voice.microphone",
          title: "Microphone",
          description: "",
          scope: "",
          granted: false,
        },
      ],
    });
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /Microphone/i);
    await page.getByLabel("Command", { exact: true }).fill("typed without grant");
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed without grant",
    );
    passed.push("ungranted microphone keeps typed fallback");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    assert.equal(await page.locator("h1").first().innerText(), "Listening");
    assert.equal(
      await page.locator('canvas[aria-label="Live microphone activity"]').count(),
      1,
    );
    await page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "partial speech" }], { isFinal: false })],
      });
    });
    await page.waitForTimeout(80);
    await page.getByLabel("Command", { exact: true }).fill("typed during capture");
    await page.evaluate(() => {
      window.__rec?.onresult({
        results: [Object.assign([{ transcript: "late after typing" }], { isFinal: true })],
      });
    });
    await page.waitForTimeout(80);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed during capture",
    );
    passed.push("typed edit during capture stays");

    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.evaluate(() => window.__tracks.forEach((t) => t.stop()));
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /disconnected|revoked|stopped/i);
    assert.notEqual(await page.locator("h1").first().innerText(), "Listening");
    passed.push("ended tracks stop capture");

    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.waitForTimeout(120);
    assert.notEqual(await page.locator("h1").first().innerText(), "Listening");
    assert.equal(
      await page.locator('canvas[aria-label="Live microphone activity"]').count(),
      0,
    );
    passed.push("stop clears listening status");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "old session speech" }], { isFinal: false })],
      });
    });
    await page.waitForTimeout(80);
    await page.getByRole("button", { name: "Disconnect", exact: true }).click();
    await page.getByLabel("Pairing key").waitFor();
    await page.evaluate(() => {
      window.__rec?.onresult({
        results: [
          Object.assign([{ transcript: "late after disconnect" }], { isFinal: true }),
        ],
      });
    });
    await pair(page);
    assert.equal(await page.getByLabel("Command", { exact: true }).inputValue(), "");
    passed.push("late transcript after disconnect does not refill next session");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      speech: ["en"],
      holdTranscribe: hold,
      transcript: "late paired transcript",
      uploads: 0,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Finish dictation" }).click();
    await page.getByText("Understanding", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.getByLabel("Command", { exact: true }).fill("typed after engine cancel");
    release();
    await page.waitForTimeout(400);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed after engine cancel",
    );
    passed.push("late engine transcript after cancel ignored");
    await page.close();
  }

  console.log(JSON.stringify({ passed: passed.length, cases: passed }));
} finally {
  await browser.close();
  await server.close();
}
