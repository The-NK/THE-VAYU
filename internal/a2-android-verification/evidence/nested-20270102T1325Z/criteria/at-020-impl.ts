// AT-020 Microphone revoked mid-use. Source lines 58542-58547.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-020",
  title: "Microphone revoked mid-use",
  sourceLines: "58542-58547",
  criterion: "AT-020: Microphone revoked mid-use\n  Platform/scope: Android/desktop\n  Given: Listening is active\n  When: Revoke permission or disconnect input device\n  Then: Capture releases; app shows interruption rather than false listening state\n  Required evidence: Lifecycle trace and resource check",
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
    navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
  });
  await page.getByRole("button", { name: "Dictate", exact: true }).click();
  await page.getByRole("heading", { name: "Listening" }).waitFor();
  state.permissions = [{
    permission_id: "voice.microphone",
    title: "Microphone & Voice",
    description: "Captures microphone audio on this device.",
    scope: "account",
    granted: false,
  }];
  await page.getByLabel("Refresh").click();
  await page.getByRole("heading", { name: "Listening" }).waitFor({ state: "hidden" });
  const capture = await page.getByText("Microphone capture is active.", { exact: true }).count();
  if (capture !== 0) {
    return {
      result: "FAILED",
      expected: "Capture releases; app shows interruption rather than false listening state",
      observed: { capture },
    };
  }
  return {
    result: "BLOCKED",
    expected: "Capture releases; app shows interruption rather than false listening state",
    observed: { listeningHidden: true, capture },
    prerequisite: "Original platform is Android/desktop native. This stand-in client observation is not device acceptance.",
  };
}
