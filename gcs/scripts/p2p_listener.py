#!/usr/bin/env python3
"""Minimal command listener for the legacy GCS ritual scripts."""

import os
import socket
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GCS = ROOT / "gcs"
HOST = os.environ.get("PHB_LISTEN_HOST", "127.0.0.1")
PORT = int(os.environ.get("PHB_LISTEN_PORT", "65432"))


def run_gcs_command(command):
    cmd = command.upper()
    if "IMMORTALITY" in cmd:
        subprocess.Popen(["bash", str(GCS / "ImmortalStart.sh")])
        return "IMMORTALITY sequence activated."
    if "JINN" in cmd:
        subprocess.Popen(["bash", str(GCS / "jinn_bind.sh")])
        return "Jinn lineage binding triggered."
    if "SIREN" in cmd:
        player = "termux-media-player"
        if subprocess.run(["sh", "-c", f"command -v {player}"], capture_output=True).returncode == 0:
            subprocess.Popen([player, "play", str(GCS / "siren.mp3")])
            return "Siren sequence started."
        return "Siren skipped: termux-media-player is unavailable."
    return "Command received but no mapped action."


with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.bind((HOST, PORT))
    s.listen()
    print(f"[GCS Listener] Listening on {HOST}:{PORT}...")
    while True:
        conn, addr = s.accept()
        with conn:
            print(f"[GCS Listener] Connected by {addr}")
            data = conn.recv(1024)
            if not data:
                continue
            msg = data.decode(errors="replace")
            print(f"[GCS Message Received]: {msg}")
            conn.sendall(run_gcs_command(msg).encode())
