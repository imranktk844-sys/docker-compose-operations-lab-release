# Docker Compose Operations Lab

An **AI-assisted learning demo**, not a production deployment or a claim of prior work. Use it to practice diagnosing why an app can be alive but still unable to serve traffic. No account, credentials, or cloud resources required.

## Actual execution screenshots

**Failure and recovery (GitHub Actions, December 21, 2026).** Readiness returns 503 while liveness remains 200, and the same container recovers without a restart.

![Actual Docker Compose recovery drill](https://github.com/imranktk844-sys/docker-compose-operations-lab-release/raw/1880889da8430eb7bb62870f12bc34c04e222d79/docker-ci-recovery.jpg)

**Automated tests (5/5 passed).**

![Actual Python CI test results](https://github.com/imranktk844-sys/docker-compose-operations-lab-release/raw/1880889da8430eb7bb62870f12bc34c04e222d79/docker-ci-tests.jpg)

[View the original CI job and logs](https://github.com/imranktk844-sys/docker-compose-operations-lab-release/actions/runs/50807922642/job/156798314994).

## Quick start

Install Docker with the Compose plugin (Docker Desktop on Windows), then open a terminal in this folder.

```sh
docker compose up --build --wait --wait-timeout 60
docker compose ps
curl -i http://127.0.0.1:8080/healthz
curl -i http://127.0.0.1:8080/readyz
```

On Windows PowerShell use `curl.exe` instead of `curl`. You can also open either URL in your browser. The demo is bound to your own computer. The container runs as UID 10001, not root.

## Break it, diagnose it, and recover

| Endpoint | Normal | Readiness marker missing |
|---|---|---|
| /healthz | 200 | 200: process is still responding |
| /readyz | 200 | 503: app is not ready to serve |
| / | 200 | 503: app refuses traffic |

1. Run `docker compose exec app rm /tmp/compose-ops-ready` to simulate lost readiness.
2. Repeat the two requests above. Run `docker compose logs --tail 20 app` to compare the HTTP responses. After roughly 10–15 seconds, `docker compose ps` should show unhealthy. This check reports status; Compose does not automatically restart a running container just because it is unhealthy.
3. Run `docker compose exec app touch /tmp/compose-ops-ready`. Confirm that HTTP 200 returns and that Compose reports healthy again after the next check.
4. Run `docker compose down` when you finish.

The file is a stand-in for a real dependency, such as a database. It is deliberately not a real dependency probe.

## Troubleshooting

- **Cannot connect to the Docker daemon:** Open Docker Desktop and wait for its engine to start; retry `docker info`.
- **Port 8080 already in use:** Change the host side in `compose.yaml` to `127.0.0.1:8081:8080`, and use port 8081 in the curl commands. The internal healthcheck stays on 8080.
- **Healthcheck keeps failing:** Run `docker compose ps` and `docker compose logs --tail 20 app`; check `docker compose exec app ls -l /tmp/compose-ops-ready`.

## Automated Compose drill

After starting the container, run `python compose_drill.py`. It checks the actual HTTP responses, waits for the Docker health state to become unhealthy and healthy again, and verifies that the container ID, restart count and start time remain unchanged. It restores the readiness marker even if an assertion fails. The drill uses only this local lab.

## Tests and CI

Run `python smoke.py` (or `py -3 smoke.py` on Windows) with Python 3.12 and no pip packages. The test launches the real service, checks startup and distinct error codes, removes the marker, verifies liveness still works, and checks recovery. Run `python -m unittest -v smoke test_compose_drill` for all five local test cases. The CI workflow is configured to validate the Compose configuration, build the container and perform the same-container failure/recovery drill, including the non-root UID check. The image tag and action major versions can move; this is a consistent setup, not a byte-for-byte reproducible build.

Verification: five local Python tests passed. The original private repository’s CI separately passed Python tests, Compose configuration, container build, the real container health and recovery drill, and cleanup. Docker is not installed in the local development environment; the container execution was verified in CI. The public release CI also passed all five Python tests, Compose validation, container build, actual unhealthy-to-healthy recovery and cleanup. [View the verified release run](https://github.com/imranktk844-sys/docker-compose-operations-lab-release/actions/runs/50807922642). See [PROJECT_REPORT.md](PROJECT_REPORT.md).

## Make it yours

Run the failure/recovery drill yourself and add a short incident note with your actual outputs: what failed, why the process was still alive, and how you verified recovery. Then change one behavior, such as the readiness check interval, and measure the time to unhealthy before and after. In an interview, explain which parts you personally ran and changed.
