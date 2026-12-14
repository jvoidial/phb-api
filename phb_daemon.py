"""Auto-repair daemon: restart the API when it stops responding."""

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime

from phb.safe_url import require_http_url

URL = require_http_url("http://127.0.0.1:8000/message")
LOG_FILE = "phb_daemon.log"
LAST_STATE_FILE = "phb_last_state.txt"
ROOT = os.path.dirname(os.path.abspath(__file__))


def log(msg):
    line = f"[{datetime.now()}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def is_alive():
    try:
        data = json.dumps({"message": "ping"}).encode("utf-8")
        req = urllib.request.Request(
            URL, data=data, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=2) as resp:  # nosec B310 - URL validated above
            return resp.status == 200
    except Exception:
        return False


def state_hash():
    try:
        return subprocess.getoutput("git rev-parse HEAD")
    except Exception:
        return "no-git"


def has_changed():
    current = state_hash()
    if not os.path.exists(LAST_STATE_FILE):
        return True, current
    with open(LAST_STATE_FILE, "r", encoding="utf-8") as fh:
        old = fh.read().strip()
    return old != current, current


def save_state(state):
    with open(LAST_STATE_FILE, "w", encoding="utf-8") as fh:
        fh.write(state)


def git_snapshot(reason="auto-repair"):
    log("📦 Creating Git snapshot...")
    try:
        subprocess.call(["git", "add", "."])
        subprocess.call(["git", "commit", "-m", f"PHB auto-repair snapshot: {reason}"])
        subprocess.call(["git", "push", "origin", "main"])
        log("🚀 GitHub sync complete")
    except Exception as exc:
        log(f"❌ Git push failed: {exc}")


def stop_uvicorn():
    if os.name == "nt":
        subprocess.call(
            ["taskkill", "/F", "/FI", "IMAGENAME eq uvicorn.exe"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return
    if shutil.which("pkill"):
        subprocess.call(["pkill", "-f", "uvicorn"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def restart_server():
    log("🔄 Restarting PHB server...")
    stop_uvicorn()
    time.sleep(2)
    subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=ROOT,
    )
    log("🚀 Server restarted")


def run_daemon():
    log("🧠 PHB AUTO-REPAIR + GITHUB DAEMON STARTED")
    last_repair = 0
    while True:
        if not is_alive():
            log("❌ System failure detected")
            restart_server()
            if time.time() - last_repair > 60:
                git_snapshot("system_recovery")
                last_repair = time.time()
        else:
            log("✔ System healthy")
        time.sleep(10)


if __name__ == "__main__":
    run_daemon()
