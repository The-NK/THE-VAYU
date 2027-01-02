// AT-022 Stop capture. Source lines 58554-58559.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-022",
  title: "Stop capture",
  sourceLines: "58554-58559",
  criterion: "AT-022: Stop capture\n  Platform/scope: Native clients\n  Given: Active microphone capture\n  When: Tap Stop or mute\n  Then: Capture ends promptly and visible state updates\n  Required evidence: Timestamped resource lifecycle and UI trace",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.permissions = [{
    permission_id: "voice.microphone",
    title: "Microphone & Voice",
    description: "Captures microphone audio on this device.",
    scope: "account",
    granted: true,
  }];
  await ctx.signIn();
  await page.evaluate(() => {
    const audio = new AudioContext();
    const dest = audio.createMediaStreamDestination();
    window.__tracks = [];
    navigator.mediaDevices.getUserMedia = async () => {
      const stream = dest.stream.clone();
      for (const track of stream.getTracks()) {
        const stop = track.stop.bind(track);
        const row = { stopped: false };
        track.stop = () => { row.stopped = true; stop(); };
        window.__tracks.push(row);
      }
      return stream;
    };
  });
  await page.getByRole("button", { name: "Dictate", exact: true }).click();
  await page.getByRole("heading", { name: "Listening" }).waitFor();
  const started = Date.now();
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await page.getByRole("heading", { name: "Listening" }).waitFor({ state: "hidden" });
  const elapsed = Date.now() - started;
  const tracks = await page.evaluate(() => window.__tracks || []);
  const stopped = tracks.length > 0 && tracks.every((row) => row.stopped);
  if (!stopped) {
    return {
      result: "FAILED",
      expected: "Capture ends promptly and visible state updates",
      observed: { tracks, elapsed },
    };
  }
  return {
    result: "BLOCKED",
    expected: "Capture ends promptly and visible state updates",
    observed: { tracksStopped: true, elapsedMs: elapsed },
    prerequisite: "Original platform is native clients. Stand-in stop timing is not native acceptance. No latency threshold was invented.",
  };
}
