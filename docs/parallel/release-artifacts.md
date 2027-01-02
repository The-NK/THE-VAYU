# Release artifacts

Recorded on the Windows Server 2022 runner. No secret values. No image was built or published from this runner.

Build version: 0.4.0
Release decision: NOT READY

## Checksums

render.yaml: 7a14cf57011f654e8ad16e98b6b7d95c878ea1b33e1ca54ccb31110a56c930ef
backend/Dockerfile: 53d223ac88235854cc35b418ffad257ad59c1b3d614ceaceed4b868ee2e96089
desktop/Dockerfile: 9e328cc9a5e6a28bb11f76549d2af51098ef734f957eedd7a939782244552e80
docker-compose.yml: fd0aa74b1408e4e9355aa8cee518b661c520e69f7a2c05e8b443b87f704125ab
staging/compose.yaml: 62067ccafa8a326360952abad817fbb4466959b6c207b52602d5a3023a7a2602
.github/workflows/ci.yml: d6217ce313bdcf079438d43e298bbad2d520ab8a1003ee0f838efb8fb117b4c8

## Limits

Staged deployment and rollback of a prior built image were not run. Docker is not installed on this runner, and deployment was not authorized. The free Render tier sleeps and is not described as always-on.
