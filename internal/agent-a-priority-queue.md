# Agent A priority queue

Release stays **NOT READY**. Environment blocker: the rebuilt VM still lacks usable virtualization. Do not repeat identical emulator, Docker, or hardware probes unless the environment changes. Agent B stays untouched. Research cancel remains blocked because `/research/query` returns the research id only when the request finishes.

Head at queue start: `cb17ecec60a1659fb274b2ffabbc1b3ff8f0eafe`.

## Eligible now

| Order | Module | Requirement IDs | Why this is next | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Composer status | R07.03, R74.04 | Mode is shown, but model and connected-device status are not near the composer. | Browser session-state |
| 2 | Settings search | R74.05 | Search filters sections by English keywords and has no empty state. Results must not expose secrets. | Browser session-state |
| 3 | Safe retry | R08.03, R08.04 | Copy and edit exist. Failed read-only work has no Retry. A consequential action must not retry from one click. | Browser session-state |
| 4 | Capability failure | R02.09, R19.01 | Capability inventory stays blank when the read fails. | Browser session-state |
| 5 | Tray activity | R33.05 | Tray and close-to-tray exist, but the tray does not show whether PC control is on. | Cargo unit tests. Native tray observation stays open. |

## Blocked

- Android emulator, physical phone, microphone, second monitor, NVDA, TalkBack, real lock screen
- Docker daemon, WSL
- Installed-app replacement
- Research cancel until Agent B exposes an in-flight id
- R124.09 and physical accessibility gates

## Resume

Continue from the latest pushed head on `cursor/native-product-agent-a-be14`. After each module, rerun the matching checks, record exact IDs, commit, push, and start the next eligible row.
