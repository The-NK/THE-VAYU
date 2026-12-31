# Agent A recovery checkpoint

Release stays **NOT READY**. This file reconstructs the missing recovery checkpoint from committed evidence. It does not change historical ledgers.

- Recovery branch: `cursor/native-product-agent-a-be14`
- Tested product revision: `449f26795fbfc7e8568e06ffdd370d2e7886a034`
- Parent: `cursor/native-product-agent-a-3c3f` at `4b458602cf602110efeb434aeb7ed0cbe46b52da`
- Shared baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736`
- Evidence detail: `docs/parallel/native-progress.md`

## What this recovery kept

Child product repairs for Windows Undo and Stop, Android pairing and voice recovery, accessibility, desktop voice, and pairing-link rejection were integrated. Origin allowlisting and overlay revocation were already on this branch before the session repair.

## What this recovery added

The installed Windows app can resume a DPAPI-protected session after restart. The pairing key is not saved. Disconnect clears the saved session.

## What is still open

Android device or emulator evidence, Docker, a second display, a microphone, screen readers, a real lock screen, installed Stop certification, and Agent B research cancel during a provider wait.

The module continuation integrated Android overlay and session repairs, desktop stale-session checks, voice language and client cancel repairs, and history isolation. The UI worktree failed the diamond 320px Assistant click and was not integrated. Windows recovery was still unfinished when this note was written.
