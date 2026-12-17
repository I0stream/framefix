#!/usr/bin/python3
"""Record one guided, silent headset clip using the normal Videos folder."""
import fcntl
import os
from pathlib import Path
import signal
import subprocess as sp
import sys
import time

import capture
import feedback

STEPS = (
    (0, "Frametop · Spread and sweep fingers"),
    (2.5, "Turn wrist · Show forearm"),
    (5, "SteamVR · Sweep hand across"),
    (7.5, "Look down · Show knee and foot"),
)
SESSION = Path(__file__).resolve().parent / "occlusion/session"


def show(label, kind="ok"):
    print(label, flush=True)
    sp.run([feedback.HELPER, kind, label], check=True, timeout=4)


def guide(proc):
    start = time.monotonic()
    for offset, label in STEPS:
        remaining = start + offset - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)
        if proc.poll() is not None:
            raise RuntimeError("Framecorder stopped early")
        show(label, "start")
    if proc.wait(timeout=12):
        raise RuntimeError("Framecorder failed")


def record():
    if capture.recording_state() != "idle":
        raise RuntimeError("Recorder busy or unavailable")
    state = sp.run([SESSION, "status"], capture_output=True, text=True, timeout=4)
    if state.returncode or not any(line.startswith("ok on ") and "room view on" in line
                                   for line in state.stdout.splitlines()):
        raise RuntimeError("Enable Room View and hand cutouts first")
    show("Sit down · Face both windows")
    show("10 seconds · Hands ready")
    dest = capture.filename(capture.VIDEO, ".mp4")
    dest = dest.with_name("Occlusion-" + dest.name.removeprefix("Framefix-"))
    with sp.Popen([capture.RECORDER, "--source", "panel", "--no-audio", "--no-perf-log",
                   "--duration", "10", dest]) as proc:
        try:
            guide(proc)
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=5)
                except sp.TimeoutExpired:
                    proc.kill()
    if not capture.has_video(dest):
        raise RuntimeError("No video frames saved")
    duration = sp.check_output(["/usr/bin/ffprobe", "-v", "error", "-show_entries",
                                "format=duration", "-of", "csv=p=0", dest], timeout=4)
    if not 9.5 <= float(duration) <= 10.5:
        raise RuntimeError("Unexpected clip length · Check Videos")
    return dest


def main():
    os.umask(0o077)
    os.environ.pop("LD_LIBRARY_PATH", None)
    os.environ.update(XDG_RUNTIME_DIR=str(capture.RUNTIME),
                      DBUS_SESSION_BUS_ADDRESS=f"unix:path={capture.RUNTIME}/bus")
    try:
        with (capture.RUNTIME / "framefix-capture.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            path = record()
    except (RuntimeError, OSError, sp.SubprocessError, ValueError, KeyboardInterrupt) as exc:
        message = str(exc) if isinstance(exc, RuntimeError) else "Test interrupted or unavailable"
        print(message, file=sys.stderr)
        feedback.tell(message, "error")
        return 1
    print(path)
    feedback.tell("Test saved · Videos/framecorder", "stop")
    return 0


if __name__ == "__main__":
    sys.exit(main())
