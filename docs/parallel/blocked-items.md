# Blocked items

Each item names the class, the dependency, the responsible party, and the next reproducible action. No blocked row was marked passed.

| ID | Class | Dependency | Responsible party | Next action |
| --- | --- | --- | --- | --- |
| R76.05 | external approval | A deployed service | Owner | Deploy only after approval, then check health auth search streaming routing and client connections |
| R94.05 | missing live credential | Authorized general web search | Owner | Provide an authorized search key and rerun the live source check |
| R122.03 | external approval | Staged deployment and Docker | Owner | Approve staging and provide Docker, then run the staged health check |
| R122.07 | missing code environment | A built image and Docker | Owner | Build the image in Docker and rerun the rollback check |
| R142.01 | missing live credential | Tavily or Brave key | Owner | Authorize one minimal credential request |
| R159.06 | external approval | Deployment approval and a live provider | Owner | Approve deployment, then run one authorized provider call |
| AT-094 | physical or container runner | Docker | Owner | Install Docker and rerun the container check |
| EXEC-025 | missing live credential | Authorized Gemini key | Owner | Provide the key and rerun the Gemini check |
| EXEC-236 | missing code environment | Isolated runner | Agent B | Keep coding execution disabled until a bounded runner exists |
| CE-014 | missing code environment | Native confirmation of the zbus advisory | Agent B | Confirm on a Rust build whether zbus 5.19.2 is linked, then update past RUSTSEC-2026-0752 |
| AX-01.1 | missing code environment | cargo and rustc for the native build | Agent B | Clone the candidate and build the desktop package when the Rust toolchain is present |
