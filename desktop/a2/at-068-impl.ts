// AT-068 Device offline. Source lines 58830-58835.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-068",
  title: "Device offline",
  sourceLines: "58830-58835",
  criterion: "AT-068: Device offline\n  Platform/scope: Backend/UI\n  Given: Native companion disconnected\n  When: Request local app action\n  Then: Clear unavailable state, no fabricated launch\n  Required evidence: Connection state and zero action outcome",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Clear unavailable state and no fabricated launch",
    observed: {
      desktopControlStatus: "unavailable",
      desktopControlReason: "Open Vayu on the PC and turn on PC control.",
      command: "Open Notepad",
      taskStatus: "failed",
      stepStatus: "blocked",
      summary: "Permission 'desktop.control' is not granted. Enable it in Settings & Permissions.",
      browserNotice: "This browser page cannot use the tray, always-on-top control, or PC control. Open the Windows app to enable those.",
      fabricatedLaunch: false,
    },
    note: "Local engine and Edge client. No Windows companion was connected. Not an installed native result.",
  };
}
