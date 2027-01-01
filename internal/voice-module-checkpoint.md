# Voice module checkpoint

Release stays **NOT READY**. This file is the Agent A voice, speech, and cancellation backlog for `cursor/voice-speech-cancel-be14`. It does not change historical ledgers, `docs/ax-current.csv`, or `docs/parallel/native-ledger.csv`. No ledger row is marked verified.

- Worktree: `C:\agent\worktrees\a-voice-be14`
- Inspected head: `f528890f9aa6300d76b549207272767ee9751e77`
- Recovery head after rebase: `cd96abed03911d93b91b2c1cb1fcd06f89fa831e`
- V2 product commit was kept and rebased onto that recovery head.
- Agent B research cancel remains blocked: `/research/query` still returns the id only when the request finishes. This continuation did not edit Agent B or backend research code.
- Wake stays off
- Microphone evidence: none on this VM. Stand-in Edge recognition and stubbed engine uploads are not microphone evidence. File transcription is not microphone evidence.

## Inspection on `f528890`

Package V2 inspected whether voice-owned language labels or live announcements stay English after the display locale changes.

Owned files inspected:

- `desktop/src/voice.ts`
- `desktop/src/engineSpeech.ts`
- `desktop/src/local.ts`
- `desktop/src/components/ResearchPanel.tsx`
- `desktop/voice_gates.mjs`

Observed with Edge on the inspected head, before the product change:

- Changing the display locale to `en-XA` or `ar-XA` updated the idle prompt and Dictate label.
- The command-surface speech language options stayed `Quick commands · EN`, `English (US)`, `English (India)`, `Hinglish`, and the other `SPEECH_LANGUAGES` labels.
- A muted Dictate announcement stayed `Microphone is muted in Voice settings.`

Those labels and announcements are produced in `desktop/src/voice.ts`. App and Settings print the exported speech labels. The defect was fixed in the owned voice files. `App.tsx` and `SettingsCenter.tsx` were not edited.

## Product change

- `desktop/src/voice.ts` keeps the English speech labels used by current tests. After the display locale changes, those visible labels follow `en-XA` or `ar-XA`.
- Voice notices, the cloud-consent prompt, timing text, and unnamed microphone or speaker fallbacks follow the same display locale.
- `desktop/src/engineSpeech.ts` passes the engine error detail. `voice.ts` announces the localized speech-failure text. English still reads `Speech failed: …`.
- `desktop/voice_gates.mjs` checks that `en-XA` and `ar-XA` change the speech labels and the muted announcement, then restores the English labels.
- After U2, that gate selects Display language by the name on the page: `Display language` before a locale change and after English is restored, `[Dîsplày làngüàgè]` while `en-XA` is active, and `لغة العرض` while `ar-XA` is active.
- `ar-XA` strings are layout-test catalog text, not verified translations.
- Speech language values stay independent of the display locale. Hinglish recognition still uses `hi-IN`.
- The old fake-voice gate was not restored. Playback Stop still uses Edge local voices.

## Left unchanged outside this package

These stay English after a display-locale change. They are not in the owned files:

- `App.tsx` accessible name `Speech language`
- Other Settings voice help text that U2 did not move into the catalog

Phase headings already follow the display catalog in `App.tsx`. Internal phase names stay `Listening`, `Speaking`, and the other English phase values used by current tests.

`ResearchPanel` still aborts the desktop research wait and ignores a late result. It does not post `/research/{id}/cancel`. Server-side cancel is not claimed.

## Tests

Runner: Windows Server 2022 VM, Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. No physical microphone. Wake stayed off. `session_state` and `security_native` were not run.

| Check | Result |
| --- | --- |
| `npm run typecheck` in `desktop` | passed |
| `node desktop/voice_gates.mjs` with Edge | 52 passed |

Stand-in cases filled drafts only. They did not use a microphone. The playback Stop case used Edge local voices and did not start audio.

## Remaining blockers

1. Keep wake off. Push-to-talk stays the only capture start.
2. Spoken English, Hindi, Telugu, and Hinglish dictation is unverified until a physical microphone run exists. Do not treat stand-in or file transcription as that evidence.
3. Server-side research cancel remains blocked because `/research/query` still returns the id only when the request finishes, and the desktop client has no in-flight id.
4. The command-surface accessible name `Speech language` stays English. `App.tsx` was not edited.
5. AT-306 remains unverified. This continuation does not claim a Tauri hide observation.
6. Release stays **NOT READY**.

## Resume action

Resume on `cursor/voice-speech-cancel-be14` in `C:\agent\worktrees\a-voice-be14` at the continuation commit that records this checkpoint. From the repository root, run `node desktop/voice_gates.mjs` with Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`. Keep wake off. Do not push, merge, or deploy. Do not edit Agent B, `App.tsx`, or `SettingsCenter.tsx`. Do not mark any ledger row verified.
