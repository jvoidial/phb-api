"""Stable launcher: single instance, port check, then uvicorn."""

import os
import socket
import sys
import tempfile
import time

PORT = int(os.environ.get("PHB_PORT", "8000"))
HOST = os.environ.get("PHB_HOST", "127.0.0.1")
LOCK_FILE = os.path.join(tempfile.gettempdir(), "phb_stable.lock")


def port_free():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((HOST, PORT))
        except OSError:
            return False
    return True


def create_lock():
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, "r", encoding="utf-8") as fh:
                old = int(fh.read().strip())
            os.kill(old, 0)
            print("❌ PHB already running")
            raise SystemExit(0)
        except (OSError, ValueError):
            pass

    with open(LOCK_FILE, "w", encoding="utf-8") as fh:
        fh.write(str(os.getpid()))


def start_api():
    print(f"🚀 Starting PHB Stable API on {HOST}:{PORT}...")
    import uvicorn

    uvicorn.run("main:app", host=HOST, port=PORT)


if __name__ == "__main__":
    print("🧠 PHB STABLE CORE BOOT")
    if not port_free():
        print(f"⚠ Port {PORT} is already in use; stop the other process first.", file=sys.stderr)
        raise SystemExit(1)
    create_lock()
    time.sleep(1)
    start_api()
