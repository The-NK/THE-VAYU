# Verified evidence map

Each working-ledger row marked VERIFIED is listed with its tested commit, platform, and observed result. A missing field would downgrade that row to IMPLEMENTED_NOT_VERIFIED. This map does not add a new VERIFIED row.

| ID | Commit | Platform | Result |
| --- | --- | --- | --- |
| R48.05 | e0f24ece3931e46fa3e39b11cb5ecd452e059778 | windows-server-2022-vm | A disposable copy reloaded one synthetic note and one pending review |
| R48.06 | e0f24ece3931e46fa3e39b11cb5ecd452e059778 | windows-server-2022-vm | The encryption key bytes were absent from the disposable data directory files after a note write |
| R48.08 | e0f24ece3931e46fa3e39b11cb5ecd452e059778 | windows-server-2022-vm | An incompatible checkpoint schema left /ready degraded and the checkpoint bytes unchanged |
| R90.01 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | API create/read/edit/search retained id and content; denied write stored nothing |
| AT-202 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | Search 12 mL returned only the calling account note ids |
| AT-350 | b747eb278d9663a26df75d8fb6590518167a37ca | windows-server-2022-vm | PDFium reopened the PDF and rendered readable English Telugu and Hindi text |
| AT-371 | 9d3b0b3c916209746b8a8608fc02f96ba4db49ff | windows-server-2022-vm | User B request for the owner task id returned the same 404 body as a missing task id |
| EXEC-241 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | POST /notes readback retained content and note_id with revision 1 |
| EXEC-242 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | Stale expected_revision returned 409 and left latest content unchanged |
| EXEC-243 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | Telugu query returned only the matching authorized note |
| EXEC-244 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | Deleted note was absent from later get and search; other account unchanged |
| EXEC-245 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | Two accounts with title Lab listed only their own contents |
| EXEC-295 | 6edc37cdd794c2bc0c1bf4bd20e6fe60c070d407 | windows-server-2022-vm | Enabled vision catalog still refused image inspect and Ask Describe photo.png returned capability mismatch with no description |
| WQ-275 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | Change Lab to 15 mL asked for stable ids and left both notes unchanged |
| WQ-276 | eaf5ab2a526e601b945685525b4943f730c9b66a | windows-server-2022-vm | Foreign note get and search returned 404 or empty without private marker |
| WQ-281 | 6ed085bc2b945a3283bdc65f712dc5803f1fb270 | windows-server-2022-vm | Create list edit and cancel kept Asia/Kolkata 09:00 as 03:30Z |
| WQ-282 | 6ed085bc2b945a3283bdc65f712dc5803f1fb270 | windows-server-2022-vm | Plan create reminder returned typed create_reminder and stored zero reminders |
| WQ-283 | 6ed085bc2b945a3283bdc65f712dc5803f1fb270 | windows-server-2022-vm | Ambiguous 8 without AM or PM asked for clarification and stored nothing |
| WQ-284 | 6ed085bc2b945a3283bdc65f712dc5803f1fb270 | windows-server-2022-vm | User B cancel of the owner reminder failed and the owner reminder stayed scheduled |
| AX-12.1 | d1058c5a1ae46731a5d563766b37a7ece921cfba | windows-server-2022-vm | 2000 pair inputs classified with labels hidden |
| AX-16.2 | 0f2364f34043f8d1f907f7acaa9378dead838371 | windows-server-2022-vm | NVIDIA env discovery kept slots base 2 and 10 |
| AX-19.1 | 6566a6a782391c1b812f1f09480f06b690d8a601 | windows-server-2022-vm | Product adapter matched 350 of 350 vendored calculation fixtures |
| AX-19.4 | 0f2364f34043f8d1f907f7acaa9378dead838371 | windows-server-2022-vm | DOCX export returned 422 and wrote no file |
| AX-20.2 | 0f2364f34043f8d1f907f7acaa9378dead838371 | windows-server-2022-vm | An interrupted bulk placement left a journal and recovery restored the original files |
| AX-20.3 | 0f2364f34043f8d1f907f7acaa9378dead838371 | windows-server-2022-vm | Path traversal and a symlink to an outside secret were refused |
| AX-21.1 | 9d3b0b3c916209746b8a8608fc02f96ba4db49ff | windows-server-2022-vm | Owner export bytes stayed unchanged after the other account used the same path |
| AX-22.2 | 0f2364f34043f8d1f907f7acaa9378dead838371 | windows-server-2022-vm | HTTP and private HTTPS destinations were rejected |

No VERIFIED row was missing a commit, platform, or result. No row was downgraded in this map.
