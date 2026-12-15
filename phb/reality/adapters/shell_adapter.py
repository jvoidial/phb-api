import shlex
import subprocess

# Read-only commands this adapter is willing to run. Anything else is refused,
# so an LLM or HTTP caller cannot turn the adapter into a remote shell.
ALLOWED_BINARIES = {
    "cat", "date", "df", "du", "echo", "grep", "head", "ls",
    "ps", "pwd", "tail", "uname", "uptime", "wc", "whoami",
}
TIMEOUT_SECONDS = 10


class ShellAdapter:
    def run(self, intent):
        cmd = intent.get("command") if isinstance(intent, dict) else None

        if not cmd or not isinstance(cmd, str):
            return {"status": "error", "reason": "no command"}

        if any(ch in cmd for ch in ";|&$`><\n"):
            return {"status": "error", "reason": "shell metacharacters are not allowed"}

        try:
            argv = shlex.split(cmd)
        except ValueError:
            return {"status": "error", "reason": "malformed command"}

        if not argv or argv[0] not in ALLOWED_BINARIES:
            return {"status": "error", "reason": "command not allowed"}

        try:
            result = subprocess.run(
                argv,
                shell=False,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return {"status": "error", "reason": "timeout"}

        return {
            "status": "executed",
            "output": result.stdout,
            "error": result.stderr
        }
