// Run from desktop. Use real Chromium tracks from its synthetic microphone only.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { createServer } from "vite";

const server = await createServer({ server: { host: "127.0.0.1", port: 0 } });
let browser;
try {
  await server.listen();
  browser = await chromium.launch({
    executablePath: process.env.CHROME || "/usr/bin/chromium",
    args: [
      "--use-fake-device-for-media-stream",
      "--autoplay-policy=no-user-gesture-required",
    ],
  });
  const page = await browser.newPage({ permissions: ["microphone"] });
  await page.goto(server.resolvedUrls.local[0]);
  await page.getByLabel("Pairing key").waitFor();
  const result = await page.evaluate(async () => {
    const { useVoice } = await import("/src/voice.ts");
    const React = (await import("/node_modules/.vite/deps/react.js")).default;
    const { createRoot } = (
      await import("/node_modules/.vite/deps/react-dom_client.js")
    ).default;
    const root = createRoot(
      document.body.appendChild(document.createElement("div")),
    );
    let voice, release;
    const messages = [];
    function Probe({ muted }) {
      voice = useVoice(
        () => {},
        (msg) => messages.push(msg),
        { muted },
      );
      return null;
    }
    const tick = () => new Promise((resolve) => setTimeout(resolve, 40));
    const wait = async (condition) => {
      for (let i = 0; i < 100; i++) {
        if (condition()) return;
        await tick();
      }
      throw new Error("Voice lifecycle did not settle");
    };
    const render = (muted) =>
      root.render(React.createElement(Probe, { muted }));
    render(false);
    await wait(() => voice);
    const devices = navigator.mediaDevices;
    const get = devices.getUserMedia.bind(devices);
    const states = [];
    for (const mode of ["stop", "pagehide", "mute", "unmount"]) {
      const stream = await get({ audio: true });
      const track = stream.getAudioTracks()[0];
      if (track.readyState !== "live") throw new Error("No live test track");
      devices.getUserMedia = () =>
        new Promise((resolve) => {
          release = () => resolve(stream);
        });
      const pending = voice.testMicrophone();
      await wait(() => voice.phase === "Testing mic");
      if (mode === "stop") voice.stop();
      if (mode === "pagehide")
        window.dispatchEvent(new PageTransitionEvent("pagehide"));
      if (mode === "mute") {
        render(true);
        await wait(() => !voice.phase);
      }
      if (mode === "unmount") root.unmount();
      release();
      await pending;
      await tick();
      states.push([mode, track.readyState, voice.micActive]);
      if (mode === "mute") {
        render(false);
        await tick();
      }
    }
    return { states, messages };
  });
  console.log(JSON.stringify(result));
  assert.deepEqual(result.messages, []);
  for (const [, state, active] of result.states) {
    assert.equal(state, "ended");
    assert.equal(active, false);
  }
} finally {
  await browser?.close();
  await server.close();
}
