import os
import shlex
import subprocess

class ShellAdapter:
    """Execute an allowlisted command without a shell.

    Disabled by default. Set PHB_SHELL_ALLOWLIST to a comma-separated list of
    executable names, or to "*" to allow every executable explicitly.
    """

    def __init__(self, allowed_commands=None):
        configured = allowed_commands
        if configured is None:
            configured = os.environ.get("PHB_SHELL_ALLOWLIST", "").split(",")
        self.allowed_commands = {c.strip() for c in configured if c.strip()}

    def run(self, intent):
        cmd = intent.get("command")

        if not cmd:
            return {"status": "error", "reason": "no command"}
        if not self.allowed_commands:
            return {"status": "blocked", "reason": "shell adapter disabled; set PHB_SHELL_ALLOWLIST"}

        try:
            argv = shlex.split(cmd)
        except ValueError as exc:
            return {"status": "error", "reason": str(exc)}
        if not argv:
            return {"status": "error", "reason": "empty command"}
        if self.allowed_commands != {"*"} and argv[0] not in self.allowed_commands:
            return {"status": "blocked", "reason": f"command not allowed: {argv[0]}"}

        try:
            result = subprocess.run(
                argv, capture_output=True, text=True, timeout=30, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"status": "error", "reason": str(exc)}

        return {
            "status": "executed",
            "output": result.stdout,
            "error": result.stderr
        }
