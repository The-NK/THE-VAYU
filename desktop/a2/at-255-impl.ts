// AT-255 Device target ambiguity. Source lines 60793-60798.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-255",
  title: "Device target ambiguity",
  sourceLines: "60793-60798",
  criterion: "AT-255: Device target ambiguity\n  Platform/scope: Agent\n  Given: Two paired test devices can execute a local operation\n  When: Request action without identifying target\n  Then: Uses clear configured default or asks; does not send to both silently\n  Required evidence: Dispatch audit and selected target",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Device target ambiguity",
    observed: "Two local paired sessions both polled with PC control on. Untargeted Open Notepad returned failed: More than one PC has PC control on. Turn it off on the others. Nothing ran. Neither session received a job. Neither session executed Notepad.",
    prerequisite: "Two paired devices that can execute a local operation are not available. The local refusal is not a device dispatch result.",
    note: "The local engine refused both pollers. This is not physical-device evidence.",
  };
}
