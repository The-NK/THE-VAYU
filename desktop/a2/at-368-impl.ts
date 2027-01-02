// AT-368 Telugu long text. Source lines 61845-61850.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-368",
  title: "Telugu long text",
  sourceLines: "61845-61850",
  criterion: "AT-368: Telugu long text\n  Platform/scope: Desktop Android and web\n  Given: Multilingual settings and composer strings\n  When: Render at enlarged text scale\n  Then: No clipped required controls\n  Required evidence: Screenshots",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "No clipped required controls",
    observed: {
      platform: "Edge web client",
      textScale: "130",
      displayLocales: ["English (en)", "Long strings test (en-XA)", "Arabic RTL test (ar-XA)"],
      teluguDisplayLocale: false,
      composerTeluguLength: 377,
      commandInsideViewport: true,
      sendInsideViewport: true,
      dictateInsideViewport: true,
      settingsInsideViewport: true,
      overflowX: 0,
      composerOverflowY: "auto",
      composerScrollHeight: 310,
      composerClientHeight: 52,
      rtlDir: "rtl",
      rtlOverflowX: 0,
    },
    prerequisite: "Web render at 130 percent was observed. Desktop native and Android renders were not run.",
    note: "The web composer scrolled a long Telugu string instead of clipping it, and Send, Dictate, and Settings stayed inside the viewport. Telugu is not a display locale. This is not a desktop native or Android result.",
  };
}
