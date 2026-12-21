# Project report — Docker Compose Operations Lab

## Objective
Practice distinguishing liveness from readiness and recovering a simulated dependency failure without restarting a healthy process. This is an AI-assisted learning lab, not a production deployment.

## Design
- A Python standard-library HTTP service exposes /healthz, /readyz and /.
- Readiness depends on a synthetic file in the container; it models a dependency signal, not a real database.
- Compose builds a non-root container, publishes the app only on loopback, and uses readiness as its health check.
- An automated drill tests the HTTP responses, polls Docker health state with a deadline, restores the marker, then verifies recovery without a changed container ID, restart count or start time.

## Reproducible demonstration
```sh
docker compose up --build --wait --wait-timeout 60
python compose_drill.py
docker compose down
```
Expected outcomes: HTTP 200 for both probes at startup; liveness 200 and readiness/app 503 after marker removal; Docker unhealthy; then readiness/app 200 and Docker healthy after marker restoration. The drill verifies that the same container recovers without restarting.

## Verified evidence
On Dec 21, 2026, Python's unittest runner passed all five cases:
1. Real local HTTP service startup, 404, readiness loss, liveness continuity, and recovery.
2. The health-state polling loop waits until healthy (mocked Docker state).
3. Polling times out on a nonmatching status (mock).
4. A stopped container fails the drill immediately (mock).
5. A wrong HTTP response is detected (mock).

The local environment has no Docker engine or Compose plugin. However, the original private repository’s GitHub Actions run completed successfully on Dec 21, 2026 for the same tracked code and test files: Python tests, Compose config, Docker build/startup, the container drill (including UID, readiness failure, healthy recovery and unchanged container identity/restart count), and cleanup all succeeded. The clean public release independently passed [CI run #1 on December 21, 2026](https://github.com/imranktk844-sys/docker-compose-operations-lab-release/actions/runs/50807922642), including all five tests and the actual Docker recovery drill.

### Observed recovery sequence (public CI)

| Stage | Liveness | Readiness | Application | Compose health |
| --- | ---: | ---: | ---: | --- |
| Startup | 200 | 200 | 200 | Healthy |
| Readiness marker removed | 200 | 503 | 503 | Unhealthy |
| Marker restored | Not rechecked | 200 | 200 | Healthy |

The recovery drill passed its same-container identity, restart-count and start-time assertions. The test deliberately changes only a synthetic readiness signal; this is evidence of recovery, not automatic restart or real dependency failover.

Evidence: [five passing tests](https://github.com/imranktk844-sys/docker-compose-operations-lab-release/actions/runs/50807922642/job/156798314994#step:4:28), [recovery logs](https://github.com/imranktk844-sys/docker-compose-operations-lab-release/actions/runs/50807922642/job/156798314994#step:7:21), and [cursor-free screenshots in the README](README.md#actual-execution-screenshots).

For manual diagnosis, inspect `docker compose ps`, then `docker compose logs --tail 20 app`. Use the readiness endpoint to distinguish a reachable process from a service ready to accept traffic. Record results before and after restoring the marker; verify the container ID and restart count, rather than assuming recovery implies a restart.

## Limitations
This demo is not orchestrator failover or real service dependency management. Docker health status alone does not restart the container or route traffic around it. It intentionally uses an isolated loopback service, synthetic state and no cloud resources. Run locally on a Docker-enabled system to reproduce the same drill yourself; the container behavior has been verified by the CI runner.

## Interview practice
Run the drill and explain why the process remained live while the app was not ready. Compare the service log, health state and restart count, and document actual outputs. Distinguish your own observations from the AI-assisted starter.
