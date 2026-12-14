"""Start the API with a single-instance guard."""

import os
import socket
import subprocess
import sys
import time

PORT = int(os.environ.get("PHB_PORT", "8000"))
HOST = os.environ.get("PHB_HOST", "127.0.0.1")


def port_free():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((HOST, PORT))
        except OSError:
            return False
    return True


def start_api():
    print("🚀 Starting PHB Safe API...")
    if not port_free():
        print(f"⚠ Port {PORT} is already in use; stop the other process first.")
        return 1
    subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", HOST, "--port", str(PORT)],
        cwd=ROOT,
    )
    return 0


if __name__ == "__main__":
    time.sleep(0.5)
    raise SystemExit(start_api())
