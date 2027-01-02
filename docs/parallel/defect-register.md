# Defect register

One full regression on tested source `0bfdbb78b1492c80b484b3b34118a0b3d33b04ff` failed `test_at378_interrupted_stream_shows_state_without_a_second_write` with HTTP 404 on stream resume. The same run skipped two public Wikipedia checks.

Disposition: the failed run was not counted. The focused rerun of the stream check passed. The counted regression then passed with 0 skipped.

Responsible component: backend stream resume.

Failed observation: resume returned 404.

Repair: no code change. The focused rerun passed.

Next independent verification: Agent C retest. The verdict stays unpromoted.

## Backend CI shallow checkout

GitHub Actions run 53247005510 on `0564c135b4930ef270c57422ca44af5dcb74e046` failed four backend checks. Run 53244212868 on `84065bae3ba5816cc02dd7cc02d244f21781a71e` failed the three history checks. The checkout used fetch depth 1.

Failed observations: provenance could not read commit `5686961c2a3046403c96275213a8f3a005586d67`; the verified-row check could not read commit `e0f24ece3931e46fa3e39b11cb5ecd452e059778`; recovery ancestry could not see commit `cd6cbd12568c217c5f9b99ceb625d77dd5caa04f`; the desktop marker scan counted zero files.

Repair: fetch a missing commit before the history check, and scan `desktop/src` when `desktop/dist` is absent. Tested source `320066978e5736f59f0439206215c423cd7dbb78` passed 1046 tests with 0 skipped. A depth-1 clone of the previous head plus this repair passed the previously failing checks.

Next independent verification: Agent C retest and the remote CI result for the pushed head. The verdict stays unpromoted.

## Pull-request detached checkout

GitHub Actions pull-request run 53251559313 on `827f221d60004fa9c365f91ffffa9560f70f640a` failed `test_ce002_recovery_commit_is_an_ancestor_of_private_voice`. The recovery ancestry assertion had already passed. The branch-name assertion failed because the pull-request checkout was detached and `rev-parse --abbrev-ref HEAD` returned `HEAD`.

The same head's push run 53251556059 succeeded. That run was not treated as the pull-request result.

Repair: accept a detached checkout only when the assigned branch tip is contained in HEAD. Local regression on the repair passed 1057 tests with 0 skipped. The remote pull-request result for the repair is still unobserved.

Next independent verification: remote CI for the repair head. The verdict stays unpromoted.
