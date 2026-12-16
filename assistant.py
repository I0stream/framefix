#!/usr/bin/python3
"""One approved read-only Codex task at a time, on the Frametop desktop."""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys

HOME = Path.home()
STATE = HOME / ".local/state/framefix/assistant"
CONFIG = HOME / ".config/framefix-projects.json"
SCRIPT = Path(__file__).resolve()
UNIT = "framefix-codex.service"
CODEX = HOME / ".local/bin/codex"

def projects():
    return json.loads(CONFIG.read_text()) if CONFIG.exists() else {"framefix": str(SCRIPT.parent)}

def current():
    f = STATE / "project"
    return f.read_text() if f.exists() else "framefix"

def folder(name):
    root = Path(projects()[name]).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Project must be a directory")
    state = STATE / hashlib.sha256(os.fsencode(root)).hexdigest()
    state.mkdir(exist_ok=True, mode=0o700)
    return root, state

def task(name, prompt):
    root, state = folder(name)
    session = state / "session"
    answer = state / "answer"
    args = [CODEX, "exec", "--sandbox", "read-only"]
    if session.exists():
        args.extend(["resume", session.read_text().strip()])
    args.extend(["--json", "-o", answer, "-"])
    with sp.Popen(args, cwd=root, stdin=sp.PIPE, stdout=sp.PIPE, text=True) as proc:
        proc.stdin.write(prompt + "\nGive a concise spoken summary first.\n")
        proc.stdin.close()
        for line in proc.stdout:
            event = json.loads(line)
            if event.get("type") == "thread.started":
                session.write_text(event["thread_id"])
        if proc.wait():
            raise RuntimeError("Codex failed")
    result = answer.read_text()
    with (state / "transcript").open("a") as log:
        log.write(f"\nYou\n{prompt}\n\nCodex\n{result}\n")
    return result

def main(action, text=""):
    os.umask(0o077)
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if action == "switch":
        folder(text)
        (STATE / "project").write_text(text)
        sp.run(["notify-send", "Codex project", text])
        return
    name = current()
    root, state = folder(name)
    if action == "show":
        sp.run(["kdialog", "--textbox", state / "transcript", "760", "520"])
    elif action == "ask" and text:
        if sp.call(["kdialog", "--yesno", f"Send to Codex for read-only review in {root}?\n\n{text}"]):
            return
        os.environ["XDG_RUNTIME_DIR"] = f"/run/user/{os.getuid()}"
        os.environ["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=" + os.environ["XDG_RUNTIME_DIR"] + "/bus"
        sp.run(["systemd-run", "--user", "--collect", "--unit", UNIT,
                "--property=RuntimeMaxSec=30min", SCRIPT, "worker", text, name], check=True)

if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "worker":
        os.umask(0o077)
        try:
            result = task(sys.argv[3], sys.argv[2])
        except Exception:
            sp.run(["notify-send", "Codex failed", "Check the framefix-codex user journal"])
            raise
        sp.run(["notify-send", "Codex finished", result[:220]])
    else:
        main(*sys.argv[1:])
