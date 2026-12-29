import os
import signal
import subprocess
import sys
import time


children: list[subprocess.Popen] = []
stopping = False


def request_stop(_signum: int, _frame: object) -> None:
    global stopping
    stopping = True


def stop_children() -> None:
    for child in children:
        if child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    deadline = time.monotonic() + 10
    for child in children:
        remaining = max(0, deadline - time.monotonic())
        try:
            child.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()


def main() -> int:
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)

    migration = subprocess.run(
        ["alembic", "upgrade", "head"],
        cwd="/app/server",
        check=False,
    )
    if migration.returncode != 0:
        return migration.returncode

    api = subprocess.Popen(
        ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"],
        cwd="/app/server",
        start_new_session=True,
    )
    children.append(api)

    frontend_environment = os.environ.copy()
    frontend_environment.setdefault("HOSTNAME", "0.0.0.0")
    frontend_environment.setdefault("PORT", "3000")
    frontend_environment.setdefault("GATEWAY_API_URL", "http://127.0.0.1:8000")
    frontend = subprocess.Popen(
        ["node", "server.js"],
        cwd="/app/client",
        env=frontend_environment,
        start_new_session=True,
    )
    children.append(frontend)

    try:
        while not stopping:
            for child in children:
                code = child.poll()
                if code is not None:
                    return code if code != 0 else 1
            time.sleep(0.25)
        return 0
    finally:
        stop_children()


if __name__ == "__main__":
    sys.exit(main())
