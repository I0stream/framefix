#!/usr/bin/python3
"""Local startup guard. No network, elevated permissions or SteamVR restarts."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import time

HOME = Path.home()
STATE = HOME / ".local/state/framefix/recovery"
CONF = HOME / ".config"
ROOT = HOME / ".local/share/frametop/releases/current"
BASE = STATE / "baseline.json"
HOLD = STATE / "hold"
NATIVE = Path("/usr/bin/steamos-nested-desktop")
FILES = ("frametop.conf", "frametop-layout.json", "frametop-voice.json", "frametop-float.json")
UNITS = CONF / "systemd/user"
APPS = HOME / ".local/share/applications"
PROGRAM = HOME / ".local/lib/framefix/recovery.py"
SERVICE = "framefix-maintenance.service"
MARK = "# Managed by Framefix recovery\n"

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)

def versions():
    os_build = next(line.split("=", 1)[1] for line in Path("/etc/os-release").read_text().splitlines()
                    if line.startswith("BUILD_ID="))
    vr = Path("/opt/steamvr/bin/version.txt").read_text().strip()
    if not os_build or not vr:
        raise ValueError("Missing version")
    return json.dumps(dict(steamos=os_build, steamvr=vr), sort_keys=True)

def reason():
    if HOLD.exists():
        return HOLD.read_text().strip() or "Manual hold"
    try:
        if BASE.read_text() != versions():
            return "SteamOS or SteamVR build changed"
        if not os.access(ROOT / "session/autostart.sh", os.X_OK):
            return "Frametop installation missing"
    except (OSError, ValueError, StopIteration):
        return "Build or baseline unavailable"
    return ""

def snapshot():
    folder = Path(tempfile.mkdtemp(prefix="settings-", dir=STATE))
    for name in FILES:
        src = CONF / name
        if src.is_file():
            shutil.copyfile(src, folder / name)
    return folder

def notify(message):
    print(message, flush=True)
    try:
        sp.run(["notify-send", "Framefix", message], timeout=5)
    except (OSError, sp.TimeoutExpired):
        pass

def report(wait=False):
    why = reason()
    if wait and not why:
        return
    folder = snapshot()
    if wait:
        notify(f"{why}. Choose Native Desktop. Frametop automatic startup is paused.")
        time.sleep(45)
    try:
        result = sp.run([ROOT / "scripts/doctor.sh"], stdout=sp.PIPE, stderr=sp.STDOUT,
                        timeout=100, text=True, errors="replace")
        log = result.stdout
        status = "checks passed" if result.returncode == 0 else "review needed"
    except (OSError, sp.TimeoutExpired) as exc:
        log, status = str(exc), "diagnostics unavailable"
    write(folder / "doctor.log", log)
    write(STATE / "latest.txt", f"{why or 'Manual check'}\n{status}\n{folder}\n")
    notify(f"Frametop {status}. Report in {folder}")
    if not wait:
        print(log)
        return int(status != "checks passed")

def managed():
    exe = "/usr/bin/python3 %h/.local/lib/framefix/recovery.py"
    entries = {}
    for part in ("autostart", "dashpatch"):
        path = UNITS / f"frametop-{part}.service.d/80-framefix.conf"
        failure = "[Unit]\nOnFailure=framefix-failure.service\n" if part == "autostart" else ""
        entries[path] = failure + f"[Service]\nExecCondition={exe} gate\n"
    entries[UNITS / SERVICE] = f"""[Unit]
Description=Framefix post-update compatibility report
After=steamvr.service
PartOf=steamvr.service
[Service]
Type=oneshot
TimeoutStartSec=180
ExecStart={exe} auto
[Install]
WantedBy=steamvr.service
"""
    entries[UNITS / "framefix-failure.service"] = f"""[Unit]
Description=Hold Frametop after desktop startup failure
[Service]
Type=oneshot
ExecStart={exe} failed
"""
    for action, name in [("native", "Framefix Safe Mode"), ("resume", "Framefix Resume")]:
        entries[APPS / f"framefix-{action}.desktop"] = f"""[Desktop Entry]
Type=Application
Name={name}
Exec=/usr/bin/python3 "{PROGRAM}" {action}
Icon=desktop
Categories=Utility;
Terminal=false
X-Steam-Controller-Template=Desktop
"""
    return entries

def systemctl(*args):
    sp.run(["systemctl", "--user", *args], check=True, timeout=20)

def setup(remove=False):
    entries = managed()
    for path in entries:
        if path.is_symlink() or (path.exists() and not path.read_text().startswith(MARK)):
            raise RuntimeError(f"Preserving unmanaged file {path}")
    if remove:
        if (UNITS / SERVICE).exists():
            systemctl("disable", SERVICE)
        for path in entries:
            path.unlink(missing_ok=True)
        if PROGRAM.exists() and PROGRAM.read_text().startswith(MARK):
            PROGRAM.unlink()
    else:
        if not os.access(NATIVE, os.X_OK):
            raise RuntimeError("Native Desktop unavailable")
        if PROGRAM.exists() and not PROGRAM.read_text().startswith(MARK):
            raise RuntimeError("Unmanaged recovery program")
        if not BASE.exists():
            snapshot()
            write(BASE, versions())
        write(PROGRAM, MARK + Path(__file__).read_text().removeprefix(MARK))
        for path, text in entries.items():
            write(path, MARK + text)
    systemctl("daemon-reload")
    if not remove:
        systemctl("enable", SERVICE)

def main(action):
    os.umask(0o077)
    STATE.mkdir(parents=True, exist_ok=True)
    bus = f"/run/user/{os.getuid()}"
    os.environ.update(XDG_RUNTIME_DIR=bus, DBUS_SESSION_BUS_ADDRESS=f"unix:path={bus}/bus")
    if action == "gate":
        why = reason()
        print(why or "Build matches baseline")
        return int(bool(why))
    if action == "status":
        print(reason() or "Automatic startup permitted")
        if (STATE / "latest.txt").exists():
            print((STATE / "latest.txt").read_text())
    elif action in ("install", "remove"):
        setup(action == "remove")
    elif action in ("safe", "native", "failed"):
        write(HOLD, "Desktop startup failed" if action == "failed" else "Safe mode selected")
        if action == "native":
            os.execv(NATIVE, [str(NATIVE)])
        notify("Frametop automatic startup paused. Choose Native Desktop.")
    elif action == "resume":
        if not os.access(ROOT / "session/autostart.sh", os.X_OK):
            raise RuntimeError("Repair Frametop before resuming")
        snapshot()
        write(BASE, versions())
        HOLD.unlink(missing_ok=True)
        notify("Frametop allowed at the next SteamVR start.")
    elif action in ("auto", "check"):
        return report(action == "auto")
    else:
        raise SystemExit("Use install, status, check, safe, resume or remove")

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) == 2 else "status"))
