"""Start voice only in a fresh, isolated Codex terminal."""
import os
import secrets
import subprocess
import time
from pathlib import Path


def start_voice(tmux):
    # F8 cannot submit a prompt or accept a trust dialog. Never target the desktop.
    for _ in range(120):
        screen = subprocess.check_output([*tmux, "capture-pane", "-p"], text=True)
        if any(line.lstrip().startswith("› ") for line in screen.splitlines()):
            subprocess.run([*tmux, "send-keys", "F8"], check=True)
            return
        time.sleep(.1)


if __name__ == "__main__":
    tmux = ["/usr/bin/tmux", "-L", "framefix-" + secrets.token_hex(12), "-f", "/dev/null"]
    size = os.get_terminal_size()
    codex = str(Path.home() / ".local/bin/codex")
    subprocess.run([*tmux, "new-session", "-d", "-x", str(size.columns), "-y", str(size.lines),
                    codex, "-C", str(Path(__file__).resolve().parent)], check=True)
    try:
        # Closing Konsole must also end the microphone session.
        subprocess.run([*tmux, "set-hook", "client-attached",
                        "set-option destroy-unattached on"], check=True)
        start_voice(tmux)
        os.execv(tmux[0], [*tmux, "attach-session"])
    finally:
        subprocess.run([*tmux, "kill-server"], check=False)
