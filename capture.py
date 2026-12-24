#!/usr/bin/python3
"""Local Framecorder controls scoped to recordings started by Framefix."""
from datetime import datetime
import fcntl
import feedback
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

RECORDER = Path.home() / ".local/bin/framecorder"
UI_CONFIG = Path.home() / ".config/framecorder/ui.conf"
SPLIT = Path.home() / ".config/framefix/separate-frame-mic"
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

def has_video(path):
    # Opening a container alone can succeed before a single video frame exists.
    if not path.is_file() or path.stat().st_size < 1:
        return False
    probe = sp.run(["env", "-u", "LD_LIBRARY_PATH", "/usr/bin/ffprobe",
                    "-v", "quiet", "-select_streams", "v:0", "-read_intervals", "%+#1",
                    "-show_entries", "packet=size", "-of", "csv=p=0", path],
                   text=True, capture_output=True, timeout=3)
    size = probe.stdout.strip().split(",")[0]
    return probe.returncode == 0 and size.isdecimal() and int(size) > 0

def frame_mic():
    sources = sp.check_output(["pactl", "list", "short", "sources"], text=True, timeout=3)
    for line in sources.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[1].endswith("alsa_input.platform-sound.HiFi__Mic__source"):
            return fields[1]
    raise RuntimeError("Frame microphone unavailable")

def mic_options(action):
    if action == "silent":
        return []
    if SPLIT.is_file():
        return ["--mic", "--mic-track", "--mic-source=" + frame_mic()]
    try:
        settings = dict(line.split("=", 1) for line in UI_CONFIG.read_text().splitlines()
                        if line.startswith(("mic=", "mic_source=", "split_audio=")))
    except OSError:
        settings = {}
    if action != "mic" and settings.get("mic") != "true":
        return []
    flags = ["--mic"]
    if settings.get("split_audio") == "true":
        flags.append("--mic-track")
    if settings.get("mic_source"):
        flags.append("--mic-source=" + settings["mic_source"])
    return flags

def start(directory, options=()):
    dest = filename(directory, ".mp4")
    run("systemd-run", "--user", "--collect", "--unit", UNIT, "--property=Type=exec",
        "--property=KillMode=mixed", "--property=KillSignal=SIGINT", "--property=TimeoutStopSec=15",
        "--property=UMask=0077", RECORDER, "--no-perf-log", *options, dest)
    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            time.sleep(.25)
            if not active():
                raise RuntimeError("Framecorder exited during startup")
            if any(has_video(p) for p in [dest, *directory.glob("*" + dest.stem + "*.part")]):
                (RUNTIME / "framefix-recording-name").write_text(dest.name)
                return dest
        raise RuntimeError("No video packets detected")
    except Exception:
        if active():
            run(*CTL, "stop", UNIT)
        raise

def screenshot(directory):
    dest = filename(directory, ".png")
    with tempfile.TemporaryDirectory(dir=RUNTIME) as tmp:
        clip = Path(tmp) / "still.mp4"
        run(RECORDER, "--no-perf-log", "--no-audio", "--duration", "1", clip)
        with tempfile.TemporaryDirectory(dir=directory) as images:
            image = Path(images) / "still.png"
            run("env", "-u", "LD_LIBRARY_PATH", "/usr/bin/ffmpeg", "-v", "error", "-nostdin", "-i", clip, "-frames:v", "1", image)
            if not has_video(image):
                raise RuntimeError("No screenshot frame")
            image.replace(dest)
    return dest

def perform(action, videos=VIDEO, pictures=PICTURES):
    with (RUNTIME / "framefix-capture.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if action == "stop":
            if not active():
                return "No Framefix recording is running"
            run(*CTL, "stop", UNIT)
            marker = RUNTIME / "framefix-recording-name"
            if marker.is_file():
                name = marker.read_text()
                marker.unlink()
                if Path(name).name == name and name.startswith("Framefix-") and has_video(videos/name):
                    return "Recording saved · " + name
            return "Recording stopped · Save unverified"
        if active() or sp.run(["pgrep", "-u", str(os.getuid()), "-x", "framecorder"],
                              stdout=sp.DEVNULL, timeout=3).returncode == 0:
            return "Framecorder is busy"
        if action in ("start", "mic", "silent"):
            flags = mic_options(action)
            label = "Recording started + mic" if flags else "Recording started · No mic"
            if "--mic-track" in flags:
                label = "Recording started · Separate mic"
            return label + " · " + start(videos, flags).name
        if action == "screenshot":
            return "Screenshot saved · " + screenshot(pictures).name
        raise ValueError("Unknown capture action")

def execute(action):
    os.umask(0o077)
    os.environ.update(XDG_RUNTIME_DIR=str(RUNTIME), DBUS_SESSION_BUS_ADDRESS=f"unix:path={RUNTIME}/bus")
    try:
        message = perform(action)
    except (RuntimeError, OSError, sp.SubprocessError):
        label = {"stop": "Stop failed · Check recorder",
                 "screenshot": "Screenshot failed"}.get(action, "Recording start failed")
        feedback.tell(label, "error")
        return 1
    print(message)
    label = message.rsplit(" · ", 1)[0]
    if label in ("Recording started · Separate mic", "Recording started + mic", "Recording started · No mic", "Recording saved", "Screenshot saved"):
        feedback.tell(label, "start" if action in ("start", "mic", "silent") else action)
        return 0
    feedback.tell(message, "error")
    return 1

if __name__ == "__main__":
    sys.exit(execute(sys.argv[1]))
