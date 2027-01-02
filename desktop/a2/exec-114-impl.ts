// EXEC-114 App shutdown. Source lines 62634-62638.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-114",
  title: "App shutdown",
  sourceLines: "62634-62638",
  criterion: "EXEC-114: App shutdown\n  Setup and fixture: Active recording\n  Operator or automated action: Close through normal control\n  Acceptance / failure boundary: OS mic indicator goes off\n  Evidence to retain: Physical observation",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "App shutdown",
    observed: "Edge test playback returned Playback interrupted, and no OS microphone indicator was available. Criterion re-read: EXEC-114: App shutdown Setup and fixture: Active recording Operator or automated action: Close through normal control Acceptance / failure boundary: OS mic indicator goes off Evide",
    prerequisite: "A successful speech playback or OS microphone indicator is required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
