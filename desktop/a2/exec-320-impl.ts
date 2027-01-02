// EXEC-320 Version labeling. Source lines 63839-63843.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-320",
  title: "Version labeling",
  sourceLines: "63839-63843",
  criterion: "EXEC-320: Version labeling\n  Setup and fixture: Same branch builds desktop and Android\n  Operator or automated action: Compare manifest\n  Acceptance / failure boundary: Both identify expected commit and version\n  Evidence to retain: Manifest diff",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAILED",
    expected: "Desktop and Android manifests identify the same expected commit and version",
    observed: {
      desktopPackageJson: "0.1.0",
      tauriConf: "0.4.0",
      cargoToml: "0.4.0",
      apkVersionName: "0.4.0",
      apkVersionCode: "4",
      freezeCommitInApkBadging: false,
      freezeCommitInTauriConf: false,
      desktopInstallerBuilt: false,
    },
    note: "Android debug APK was built. The desktop installer was not built because the Rust toolchain is absent. Source manifests and APK badging still disagree on version and do not name commit 0a38194.",
  };
}
