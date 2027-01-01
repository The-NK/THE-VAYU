# Agent A priority queue

Release stays **NOT READY**. Environment blocker: the rebuilt VM still lacks usable virtualization. Do not repeat identical emulator, Docker, or hardware probes unless the environment changes. Agent B stays untouched. Research cancel remains blocked because `/research/query` returns the research id only when the request finishes.

Head at queue start: `cb17ecec60a1659fb274b2ffabbc1b3ff8f0eafe`.
Product checkpoint: `63afa8cd8f6c8deba7154c5c62c7bff347cbb67d`.

## Done on this pass

| Module | Requirement IDs | Status after evidence |
| --- | --- | --- |
| Composer status | R07.03 | IMPLEMENTED_NOT_VERIFIED from session-state |
| Settings search | R74.05 | IMPLEMENTED_NOT_VERIFIED from session-state |
| Safe retry | R08.03, R08.04 | IMPLEMENTED_NOT_VERIFIED from session-state |
| Capability failure | R02.09 | IMPLEMENTED_NOT_VERIFIED from session-state |
| Tray activity | R33.05 | Still NOT_RUN. Labels and tooltip are unit-tested. Native tray was not observed. |

## Eligible now

| Order | Module | Requirement IDs | Why this is next | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Confirmation detail | R14.01, R14.05, R14.07 | Confirmation shows the step summary, recipient, and path. Target, payload, consequence, and an edit path at the confirmation point are still incomplete. | Browser session-state |
| 2 | Capability suggestions | R07.06, R07.07 | Example commands are static. A missing permission or integration does not explain why a suggestion is unavailable. | Browser session-state |
| 3 | Task result distinction | R08.01, R08.05, R13.01 | User text, assistant output, and tool results are not yet checked as a coherent sequence. | Browser session-state |
| 4 | Model and tool tags | R74.04 | Composer now shows the model. Tool selection and capability tags still need a dedicated check. | Browser session-state |

## Blocked

- Android emulator, physical phone, microphone, second monitor, NVDA, TalkBack, real lock screen
- Docker daemon, WSL
- Installed-app replacement
- Research cancel until Agent B exposes an in-flight id
- R124.09 and physical accessibility gates

## Resume

Continue from the latest pushed head on `cursor/native-product-agent-a-be14`. After each module, rerun the matching checks, record exact IDs, commit, push, and start the next eligible row.
