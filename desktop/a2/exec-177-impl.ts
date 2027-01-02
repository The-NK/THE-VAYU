// EXEC-177 Permission revoke. Source lines 63004-63008.
// Overlay or mic permission removed mid-session; recording stops without crash.
// Stand-in client only. Native overlay and OS permission proof stay open.

export const meta = {
  id: "EXEC-177",
  title: "Permission revoke",
  sourceLines: "63004-63008",
  criterion:
    "Overlay or mic permission removed mid-session. Observe service. Overlay or recording stops without crash.",
  needsBrowser: true,
};

type Ctx = {
  page: any;
  state: any;
  signIn: () => Promise<void>;
};

export async function run(ctx: Ctx) {
  const { page, state } = ctx;
  state.permissions = [
    {
      permission_id: "voice.microphone",
      title: "Microphone & Voice",
      description: "Captures microphone audio on this device.",
      scope: "account",
      granted: true,
    },
  ];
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
        track.stop = () => {
          row.stopped = true;
          stop();
        };
        window.__tracks.push(row);
      }
      return stream;
    };
  });
  await page.getByRole("button", { name: "Dictate", exact: true }).click();
  await page.getByRole("heading", { name: "Listening" }).waitFor();
  state.permissions = [
    {
      permission_id: "voice.microphone",
      title: "Microphone & Voice",
      description: "Captures microphone audio on this device.",
      scope: "account",
      granted: false,
    },
  ];
  await page.getByLabel("Refresh").click();
  await page.getByRole("heading", { name: "Listening" }).waitFor({ state: "hidden" });
  const capture = await page.getByText("Microphone capture is active.", { exact: true }).count();
  const crashed = await page.getByText("Conversation", { exact: true }).count();
  const tracks = await page.evaluate(() => window.__tracks || []);
  const command = page.getByRole("textbox", { name: "Command", exact: true });
  await command.fill("still usable after revoke");
  const typed = await command.inputValue();
  const stopped = tracks.length > 0 && tracks.every((row: { stopped: boolean }) => row.stopped);
  if (capture !== 0 || crashed === 0 || !stopped || typed !== "still usable after revoke") {
    return {
      result: "FAILED",
      expected: "Recording stops without crash and the typed interface remains usable",
      observed: { capture, conversationVisible: crashed, tracks, typed },
    };
  }
  return {
    result: "PASS",
    expected: "Recording stops without crash and the typed interface remains usable",
    observed: {
      capture,
      conversationVisible: crashed,
      tracksStopped: stopped,
      typed,
      overlay: "Native overlay was not present on this browser client",
    },
    note: "Stand-in microphone and permission list. Not an installed overlay or OS revoke result.",
  };
}
