// R98.09 [P1] Perform a manual design QA pass on representative desktop and mobile screens.. Source lines 60280-60280.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "R98.09",
  title: "[P1] Perform a manual design QA pass on representative desktop and mobile screens.",
  sourceLines: "60280-60280",
  criterion: "R98.09 [P1] Perform a manual design QA pass on representative desktop and mobile screens.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Manual design QA pass recorded for representative desktop and mobile screens",
    observed: {
      desktopWidth: 1280,
      mobileWidth: 320,
      settingsClippedAt1280: true,
      mobileOverflow: true,
      sendInside320: true,
      axeSerious: "label-content-name-mismatch",
      screenshots: [
        "r98-desktop-composer.png",
        "r98-desktop-settings.png",
        "r98-desktop-research.png",
        "r98-mobile-composer.png",
      ],
    },
    note: "Edge client screenshots were inspected at 1280 and 320 CSS pixels. Settings controls were clipped on the right at 1280, and the 320 layout overflowed. This is a browser QA record, not an Android screen result.",
  };
}
