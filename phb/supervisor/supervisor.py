import subprocess
import time

SERVICES=["8000","8001","8002"]

while True:
    print("[SUPERVISOR] health check...")

    for port in SERVICES:
        try:
            result = subprocess.run(
                ["curl", "-s", f"http://127.0.0.1:{port}"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        except OSError as exc:
            print(f"[SUPERVISOR] service {port} probe failed: {exc}")
            continue
        if result.returncode != 0:
            print(f"[SUPERVISOR] service {port} down -> restart trigger")

    time.sleep(10)
