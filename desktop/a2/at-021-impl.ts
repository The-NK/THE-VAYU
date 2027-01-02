// AT-021 Microphone switch. Source lines 58548-58553.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-021",
  title: "Microphone switch",
  sourceLines: "58548-58553",
  criterion: "AT-021: Microphone switch\n  Platform/scope: Desktop\n  Given: Two supported synthetic/test audio devices\n  When: Change selected microphone while idle then listen\n  Then: Correct device used; old resources released\n  Required evidence: Device identifier redacted and audio test",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Microphone switch",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
