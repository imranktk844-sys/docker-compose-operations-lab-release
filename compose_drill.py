"""Run a real container failure/recovery drill on the local Compose lab.

Start the service with docker compose up --build --wait first. Only the
lab's own readiness marker is altered; no host data or remote targets.
"""
import json
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import urlopen

BASE = "http://127.0.0.1:8080"
MARKER = "/tmp/compose-ops-ready"


def run(*args):
    return subprocess.check_output(args, text=True, timeout=20).strip()


def inspect(container):
    return json.loads(run("docker", "inspect", container))[0]


def wait_health(container, target, timeout=40, *, clock=time.monotonic, pause=time.sleep):
    deadline = clock() + timeout
    while True:
        state = inspect(container)["State"]
        if not state["Running"]:
            raise RuntimeError("Container is no longer running")
        status = state["Health"]["Status"]
        if status == target:
            return
        if clock() >= deadline:
            raise TimeoutError(f"Expected {target}, last status {status}")
        pause(1)


def request(path):
    try:
        response = urlopen(BASE + path, timeout=3)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, json.load(response)


def require_http(path, status, body):
    actual = request(path)
    if actual != (status, body):
        raise AssertionError(f"{path}: expected {(status, body)}, got {actual}")
    print(f"{path}: {status}", flush=True)


def main():
    container = run("docker", "compose", "ps", "-q", "app")
    if not container or "\n" in container:
        raise RuntimeError("Expected one running Compose app container")
    baseline = inspect(container)
    if run("docker", "compose", "exec", "-T", "app", "id", "-u") != "10001":
        raise AssertionError("Service is not running as UID 10001")
    wait_health(container, "healthy")
    require_http("/healthz", 200, {"alive": True})
    require_http("/readyz", 200, {"ready": True})
    require_http("/", 200, {"ready": True, "service": "compose-ops-lab"})
    try:
        run("docker", "compose", "exec", "-T", "app", "rm", MARKER)
        require_http("/healthz", 200, {"alive": True})
        require_http("/readyz", 503, {"ready": False})
        require_http("/", 503, {"ready": False})
        wait_health(container, "unhealthy")
        print("Compose status: unhealthy", flush=True)
    finally:
        run("docker", "compose", "exec", "-T", "app", "touch", MARKER)
    wait_health(container, "healthy")
    require_http("/readyz", 200, {"ready": True})
    require_http("/", 200, {"ready": True, "service": "compose-ops-lab"})
    final = inspect(container)
    if (baseline["Id"], baseline["RestartCount"], baseline["State"]["StartedAt"]) != (
        final["Id"], final["RestartCount"], final["State"]["StartedAt"]
    ):
        raise AssertionError("Container restarted or was replaced during drill")
    if run("docker", "compose", "ps", "-q", "app") != container:
        raise AssertionError("Compose app was replaced during drill")
    print("PASS: same container recovered without restarting", flush=True)


if __name__ == "__main__":
    main()
