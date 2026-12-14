"""Start the API, check /health, then stop it. Works on every OS."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request

PORT = "8765"
BASE = f"http://127.0.0.1:{PORT}"


def main() -> int:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", PORT,
         "--log-level", "warning"],
    )
    try:
        for _ in range(40):
            try:
                with urllib.request.urlopen(BASE + "/health", timeout=1) as resp:  # nosec B310 - loopback URL
                    body = json.loads(resp.read())
                assert body["status"] == "online", body
                print("health ok:", body)
                return 0
            except Exception:
                time.sleep(0.25)
        print("server did not become healthy", file=sys.stderr)
        return 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
