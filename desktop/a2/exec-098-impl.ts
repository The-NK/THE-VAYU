// EXEC-098 License review. Source lines 62544-62548.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-098",
  title: "License review",
  sourceLines: "62544-62548",
  criterion: "EXEC-098: License review\n  Setup and fixture: Pinned code models and VAD\n  Operator or automated action: Inspect notices\n  Acceptance / failure boundary: Distribution terms documented and included\n  Evidence to retain: Notice files",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAILED",
    expected: "Distribution terms documented and included",
    observed: {
      voiceSettings: "Pinned speech pack: vosk-model-small-en-us-0.15 · Apache-2.0 · vosk-browser 0.0.8",
      productLicenseFiles: [],
      voskBrowserPackageFiles: ["README.md", "package.json", "dist"],
      voskBrowserLicenseField: "Apache-2.0",
    },
    note: "Voice settings name Apache-2.0, but the product tree and the installed vosk-browser package contain no LICENSE or NOTICE file.",
  };
}
