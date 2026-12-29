# Verification and remaining work

**Release status is incomplete.** These results cover a single-owner development candidate tested on a shared Linux cloud machine. They do not establish readiness for public or multi-user use.

## Results

| Gate | Evidence |
|---|---|
| FastAPI | 28 pytest cases passed. Ruff passed. One Starlette warning about the TestClient HTTP dependency |
| Security | Anonymous access denied, revoked session refusal, foreign origin denial, private cache headers, payload limits, rate limiting, production configuration failure, secret rejection, sandbox restrictions, consent, replay, confirmation and undo tests. Eight simultaneous duplicate submissions created one note |
| Kotlin | LocalSafetyGuard and its JUnit tests compiled with Kotlin 2.0.21. All three passed. No Android APK, emulator or device test |
| Rust | Both standalone safety.rs tests passed under rustc. The full Tauri runtime was not built |
| Browser | Production React build and Chromium smoke passed. Paired against a real local Uvicorn instance. Checked notes, calendar, a timed reminder, search preview, blocking, preference creation and deletion, network loss and retry. Additional test passed microphone denial, cancel, approve, undo, filter and logout |
| Visual | Inspected [desktop](screens/desktop.png) at 1400 × 940 and [mobile viewport](screens/mobile.png) at 390 × 844. No horizontal overflow or axe violations on those two conversation screens. Reduced motion was on. This is not a screen reader or device audit |
| Dependencies | npm audit reported no known vulnerabilities after overriding uuid to 11.1.1. pip-audit reported none after updating test-environment pip to 26.3.1. The editable project was excluded. Native dependency graphs, container OS and prebundled WASM did not receive a comprehensive audit |
| Containers | Built FastAPI and web images using a BuildKit CA secret. Docker reported both healthy. Tested PORT 9372, unauthenticated refusal and 50 authenticated commands on the engine. Read-only unprivileged web runtime served HTML, capture worklet, 41,206,315-byte speech model and health. Fixed restricted file modes and proxy interference with the web health probe. The final quick-command UI was tested as a separate production Vite build after the image check |
| Deployment | Compose configuration validated. render.yaml passed the JSON schema downloaded from render.com. No live Render or GitHub Actions run, provisioning, publication, provider integration or SRIT change |

## Latency, accuracy and reliability

The real Vosk decoder ran in Chromium. Chromium injected WAV files through a virtual input device. These tests exercised audio capture, worklet, endpoint detection and recognition without a physical microphone. The meter timing starts at a mic click and ends at visible canvas creation. Finalization measures from the last RMS activity over threshold, which is an estimate. Browser automation clicked Send only after checking or explicitly editing the transcript.

| Input and mode | Text result | Cold start | Last sound to text | Click to reviewed result | Second start |
|---|---|---:|---:|---:|---:|
| Vosk sample first phrase, dictation | one zero zero zero one | 10.72 s | 9.31 s | Draft only | 723 ms |
| Flite “list events”, dictation | least events, corrected before sending | 13.61 s | 2.70 s | 18.98 s | 177 ms |
| Flite “show my calendar”, dictation | sean the calendar | 13.63 s | 2.18 s | Not sent | — |
| Same “list events”, Quick commands | Exact | 11.47 s | 807 ms | 14.21 s | 250 ms |
| Same “show my calendar”, Quick commands | Exact | 8.19 s | 1.31 s | 12.43 s | 164 ms |

General dictation got one of three distinct short phrases exactly right in these runs. An earlier “list events” attempt produced “blessed events”. An early four-second local finalization deadline truncated the digit recording. Extending the local deadline and reusing the model improved completion and repeat startup. The restricted grammar got both synthetic command phrases exactly right after tuning on those phrases. This is a regression check, not an independent accuracy estimate. Incorrect drafts were never automatically executed. Escape interrupted a second recording. No cloud recognition was authorized.

On 50 serial List events requests to a fresh loopback Docker service all 50 reached completed status. Median round trip was **18.83 ms**, p95 **150.98 ms**. Engine time measured inside the producer had median **6.22 ms** and p95 **22.36 ms**. The remainder includes HTTP, queuing, client and container overhead. No WAN delay was measured. The engine used 1.01 CPU seconds over the run. Process RSS went from 64.26 to 64.63 MiB. This is a short run, not a peak memory or load test.

The final Vite build reported 178.33 kB initial JavaScript (57.61 kB gzip), 5.45 kB CSS (2.09 kB gzip) and a separately loaded 5,787.57 kB recognition module (2,346.46 kB gzip). Vite warns about that lazy chunk. A normal engine command uses one streaming POST instead of a POST and six refresh requests. The first local capture also requests the model and worklet. The second start reused the worker and only probed model availability. No microphone payload was sent to FastAPI.

## Reproduce

Use a fresh disposable data root and local pairing key. The browser scripts clear history, grant permissions, write notes, edit memory and take screenshots. Never point them at a real workspace. With the README engine running on 8420 and the production frontend built, serve the dist directory on loopback port 8080. Export the same disposable VAYU_PAIRING_KEY to the test process. Set CHROME if Chromium is outside /usr/bin/chromium.

```sh
cd desktop
export CLIENT=http://127.0.0.1:8080
node smoke.mjs
node boundaries.mjs
curl -fsSL https://raw.githubusercontent.com/alphacep/vosk-api/master/python/example/test.wav -o /tmp/vayu-digits.wav
SAMPLE=/tmp/vayu-digits.wav node fixture.mjs
ffmpeg -loglevel error -f lavfi -i "flite=text='list events':voice=slt" -af 'adelay=900,apad=pad_dur=5' -ar 16000 /tmp/vayu-list.wav
ffmpeg -loglevel error -f lavfi -i "flite=text='show my calendar':voice=slt" -af 'adelay=900,apad=pad_dur=5' -ar 16000 /tmp/vayu-show.wav
QUICK=1 EXPECT='list events' SAMPLE=/tmp/vayu-list.wav node fixture.mjs
QUICK=1 EXPECT='show my calendar' SAMPLE=/tmp/vayu-show.wav node fixture.mjs
TEST_EDIT=1 EXPECT='list events' SAMPLE=/tmp/vayu-list.wav node fixture.mjs
```

For the benchmark, build the backend image as vayu-engine and export fresh secret values following the deployment guide. Run from the repository root with the Python environment active.

```sh
docker run --rm -d --name vayu-verified -p 127.0.0.1:9372:9372 -e PORT=9372 -e VAYU_PAIRING_KEY -e VAYU_ENCRYPTION_KEY vayu-engine
curl -fsS --retry 5 --retry-connrefused http://127.0.0.1:9372/health
python backend/benchmark.py
docker stop vayu-verified
```

## Open release gates

1. Benchmark unseen speakers, noisy rooms and longer utterances. Improve free-form dictation and cold start. Test local playback, interruption and resume with actual installed voices. Verify multilingual services on the target platforms.
2. Build and test Android and Tauri on supported devices, including pairing expiry, microphone denial, lifecycle, accessibility and calendar handling. Verify WebKit, Firefox, Safari, screen readers and keyboard navigation across all tabs.
3. Review client-side permissions and provider disclosures, isolate identities before any shared use and test bearer revocation, persistence, key rotation and recovery under failures. Establish log retention, quota limits and backups. Test sustained traffic and restart-safe deduplication before enabling external side effects.
4. Validate the exact release images together behind the intended TLS proxy, check cloud streaming, and run native and image vulnerability scans. Review the existing GitHub workflow before pushing to main because it can publish images.
5. External calls, delivery, hosted reminders, synced calendars, autonomous routines and general OS controls are unavailable. Only add a provider with separate authorization and verifiable receipts. No public deployment is approved.
