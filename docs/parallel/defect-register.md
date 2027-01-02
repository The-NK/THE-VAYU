# Defect register

One full regression on tested source `0bfdbb78b1492c80b484b3b34118a0b3d33b04ff` failed `test_at378_interrupted_stream_shows_state_without_a_second_write` with HTTP 404 on stream resume. The same run skipped two public Wikipedia checks.

Disposition: the failed run was not counted. The focused rerun of the stream check passed. The counted regression then passed with 0 skipped.

Responsible component: backend stream resume.

Failed observation: resume returned 404.

Repair: no code change. The focused rerun passed.

Next independent verification: Agent C retest. The verdict stays unpromoted.
