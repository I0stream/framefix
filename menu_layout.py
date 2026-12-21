"""Private screen centre offsets in a level, metre-scale SteamVR bar frame."""
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

FILE = Path.home() / ".config/framefix/menu-row.json"


def frame(values):
    if len(values) != 13 or int(values[0]) != 1:
        raise ValueError("Open the SteamVR dashboard first")
    m = list(map(float, values[1:]))
    if not all(map(math.isfinite, m)) or math.hypot(m[0], m[8]) < .001:
        raise ValueError("SteamVR menu pose unavailable")
    return m[3::4], math.degrees(math.atan2(-m[8], m[0]))


def current():
    return frame(subprocess.check_output([os.environ["FRAMEFIX_MENU_POSE"]], text=True).split())


def offsets(ft, menu, centres):
    origin, yaw = menu
    return {str(n): ft.turn_yaw([a-b for a, b in zip(point, origin)], -yaw)
            for n, point in centres.items()}


def targets(ft, menu, saved, eye):
    origin, yaw = menu
    poses = {}
    for n, offset in saved.items():
        if len(offset) != 3 or not all(map(math.isfinite, offset)):
            raise ValueError("Invalid saved centre")
        point = [a+b for a, b in zip(origin, ft.turn_yaw(offset, yaw))]
        x, y, z = [a-b for a, b in zip(point, eye)]
        horizontal = math.hypot(x, z)
        if horizontal < .01:
            raise ValueError("Cannot orient a screen directly above or below the headset")
        poses[int(n)] = (*point, math.degrees(math.atan2(-x, -z)),
                         math.degrees(math.atan2(y, horizontal)))
    return poses


def save(saved, path=FILE):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
        json.dump(saved, out, allow_nan=False)
    os.replace(out.name, path)
