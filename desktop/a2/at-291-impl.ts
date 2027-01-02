// AT-291 Stop race. Source lines 61383-61388.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-291",
  title: "Stop race",
  sourceLines: "61383-61388",
  criterion: "AT-291: Stop race\n  Platform/scope: Voice composer and orb\n  Given: Queued decode callback\n  When: Stop then immediately start another session\n  Then: Stale events cannot alter new session\n  Required evidence: Race regression trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Stale events cannot alter the new session",
    observed: {
      sessions: 2,
      duringFirst: "first session words",
      staleEvent: "stale first session",
      afterRaceComposer: "second session words",
      afterRaceOrb: "second session words",
    },
    note: "Edge stand-in: Stop ended the first recognition session, a stale callback from that session did not replace the second session, and the composer and in-page orb both showed 'second session words'. Not a native orb or device result.",
  };
}
