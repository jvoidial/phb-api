"""Single-instance launcher for the PHB kernel API."""

import os
import signal
import socket
import sys
import time

PORT = int(os.environ.get("PHB_PORT", "8000"))
HOST = os.environ.get("PHB_HOST", "127.0.0.1")

BASE = os.path.expanduser(os.environ.get("PHB_HOME", "~/.phb"))
os.makedirs(BASE, exist_ok=True)

LOCK = os.path.join(BASE, "lock.pid")


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _terminate(pid):
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        pass


def acquire_lock():
    if os.path.exists(LOCK):
        try:
            pid = int(open(LOCK, encoding="utf-8").read().strip())
        except (OSError, ValueError):
            pid = 0
        if pid and pid != os.getpid() and _pid_alive(pid):
            _terminate(pid)
            time.sleep(0.5)

    with open(LOCK, "w", encoding="utf-8") as fh:
        fh.write(str(os.getpid()))


def port_free():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((HOST, PORT))
        except OSError:
            return False
    return True


def cleanup():
    if not port_free():
        print(f"⚠ Port {PORT} is already in use; stop the other process first.", file=sys.stderr)


def start():
    import uvicorn

    uvicorn.run("phb.main:app", host=HOST, port=PORT)


if __name__ == "__main__":
    print("🧠 PHB UNIFIED OS BOOT")
    acquire_lock()
    cleanup()
    time.sleep(1)
    print(f"🚀 Starting kernel on {HOST}:{PORT}...")
    start()
