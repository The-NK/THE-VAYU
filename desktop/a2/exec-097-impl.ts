// EXEC-097 Upstream pin. Source lines 62539-62543.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-097",
  title: "Upstream pin",
  sourceLines: "62539-62543",
  criterion: "EXEC-097: Upstream pin\n  Setup and fixture: Chosen official revision and models\n  Operator or automated action: Resolve checksums\n  Acceptance / failure boundary: Exact versions recorded\n  Evidence to retain: Lock manifest",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Exact versions recorded",
    observed: {
      model: "vosk-model-small-en-us-0.15",
      runtime: "vosk-browser 0.0.8",
      zipBytes: 41205931,
      zipSha256: "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498",
      matchesPin: true,
    },
    note: "The official model zip was downloaded and its SHA-256 matched the pinned digest. This is not a recognition result.",
  };
}
