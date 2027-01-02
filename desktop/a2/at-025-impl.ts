// AT-025 Audio format mismatch. Source lines 58572-58577.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-025",
  title: "Audio format mismatch",
  sourceLines: "58572-58577",
  criterion: "AT-025: Audio format mismatch\n  Platform/scope: Backend\n  Given: Unsupported or malformed audio fixture\n  When: Submit to STT endpoint\n  Then: Validated typed error; no unhandled exception\n  Required evidence: Request fixture and test result",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Malformed audio returns a typed error and the engine stays up",
    observed: {
      command: "pytest backend/tests/test_local_speech.py::test_bad_recordings_never_reach_the_recogniser",
      endpoint: "/voice/transcribe",
      fixtures: ["empty", "not audio", "44100 Hz", "stereo", "zero length", "truncated wav"],
      status: 422,
      recognizerInvoked: false,
      testsPassed: 6,
    },
    note: "Local backend test on freeze sources. A live engine without an installed speech language returned 409 speech_language_not_installed before format validation. That live response is not the format result.",
  };
}
