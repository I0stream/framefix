#!/usr/bin/python3
"""Local Framecorder controls scoped to recordings started by Framefix."""
from datetime import datetime
import fcntl
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

RECORDER = Path.home() / ".local/bin/framecorder"
UNIT = "framefix-recording.service"
RUNTIME = Path("/run/user") / str(os.getuid())
VIDEO = Path.home() / "Videos/framecorder"
PICTURES = Path.home() / "Pictures/Framefix"
CTL = ["systemctl", "--user"]

def run(*args, timeout=20):
    sp.run(args, check=True, timeout=timeout)

def active():
    return sp.run([*CTL, "is-active", "--quiet", UNIT], timeout=4).returncode == 0

def recording_state():
    """Use the host bus even when the command sheet runs inside Plasma."""
    result = sp.run([*CTL, "show", UNIT, "-p", "ActiveState", "--value"],
                    env=dict(os.environ, XDG_RUNTIME_DIR=str(RUNTIME),
                             DBUS_SESSION_BUS_ADDRESS=f"unix:path={RUNTIME}/bus"),
                    text=True, capture_output=True, timeout=2)
    state = result.stdout.strip()
    if state == "active":
        return "running"
    if state in ("activating", "deactivating"):
        return "changing"
    if state not in ("inactive", "failed"):
        return "unknown"
    busy = sp.run(["pgrep", "-u", str(os.getuid()), "-x", "framecorder"],
                  stdout=sp.DEVNULL, timeout=2)
    return {0: "other", 1: "idle"}.get(busy.returncode, "unknown")

def filename(directory, suffix):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return directory / (datetime.now().strftime("Framefix-%Y%m%d-%H%M%S-%f") + suffix)

def start(directory):
    dest = filename(directory, ".mp4")
    run("systemd-run", "--user", "--collect", "--unit", UNIT, "--property=Type=exec",
        "--property=KillMode=mixed", "--property=KillSignal=SIGINT", "--property=TimeoutStopSec=15",
        "--property=UMask=0077", RECORDER, "--no-perf-log", dest)
    for _ in range(20):
        time.sleep(.25)
        if not active():
            raise RuntimeError("Framecorder exited during startup")
        if dest.exists() or any(directory.glob("*" + dest.stem + "*.part")):
            return dest
    run(*CTL, "stop", UNIT)
    raise RuntimeError("No video file created")

def screenshot(directory):
    dest = filename(directory, ".png")
    with tempfile.TemporaryDirectory(dir=RUNTIME) as tmp:
        clip = Path(tmp) / "still.mp4"
        run(RECORDER, "--no-perf-log", "--no-audio", "--duration", "1", clip)
        with tempfile.TemporaryDirectory(dir=directory) as images:
            image = Path(images) / "still.png"
            run("env", "-u", "LD_LIBRARY_PATH", "/usr/bin/ffmpeg", "-v", "error", "-nostdin", "-i", clip, "-frames:v", "1", image)
            image.replace(dest)
    return dest

def perform(action, videos=VIDEO, pictures=PICTURES):
    with (RUNTIME / "framefix-capture.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if action == "stop":
            if not active():
                return "No Framefix recording is running"
            run(*CTL, "stop", UNIT)
            return "Recording stopped"
        if active() or sp.run(["pgrep", "-u", str(os.getuid()), "-x", "framecorder"],
                              stdout=sp.DEVNULL, timeout=3).returncode == 0:
            return "Framecorder is busy"
        if action == "start":
            return "Recording started · " + start(videos).name
        if action == "screenshot":
            return "Screenshot saved · " + screenshot(pictures).name
        raise ValueError("Unknown capture action")

if __name__ == "__main__":
    os.umask(0o077)
    os.environ.update(XDG_RUNTIME_DIR=str(RUNTIME), DBUS_SESSION_BUS_ADDRESS=f"unix:path={RUNTIME}/bus")
    try:
        message = perform(sys.argv[1])
    except (RuntimeError, OSError, sp.SubprocessError) as exc:
        print(exc, file=sys.stderr)
        sp.run(["notify-send", "Framefix", "Capture failed. Check Framecorder."])
        sys.exit(1)
    print(message)
    sp.run(["notify-send", "Framefix", message])
