"""Local status cues. Callers supply fixed labels, never recognized speech."""
from array import array
import json
import math
import os
from pathlib import Path
import subprocess as sp

HELPER = Path.home()/".local/lib/framefix/feedback"
CONFIG = Path.home()/".config/frametop-voice.json"
NOTES = {
    "start": (523, 784, 1047),
    "stop": (1047, 784, 523),
    "screenshot": (1175, 1568),
    "ok": (880,),
    "error": (330, 220),
}

def tone(kind):
    samples = array("h")
    length = 2880 if kind == "screenshot" else 4800
    for hz in NOTES[kind]:
        for n in range(length):
            envelope = min(1, n/240, (length-n)/720)
            samples.append(round(5100 * envelope * math.sin(2*math.pi*hz*n/48000)))
        samples.extend([0]*720)
    return samples.tobytes()

def tell(label, kind="ok"):
    env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}",
               DBUS_SESSION_BUS_ADDRESS=f"unix:path=/run/user/{os.getuid()}/bus")
    env.pop("LD_LIBRARY_PATH", None)
    # Audio and visual feedback are independent. Neither can fail the action.
    try:
        if not CONFIG.exists() or json.loads(CONFIG.read_text()).get("sounds", True):
            sp.run(["/usr/bin/pw-play", "--raw", "--rate=48000", "--channels=1",
                    "--format=s16", "-"], input=tone(kind), env=env, timeout=2, check=True)
    except (OSError, sp.SubprocessError, ValueError, AttributeError):
        pass
    try:
        sp.run([HELPER, kind, label], env=env, timeout=4, check=True)
    except (OSError, sp.SubprocessError):
        try:
            sp.run(["notify-send", "Framefix", label], env=env, timeout=2)
        except (OSError, sp.SubprocessError):
            pass
