"""Compare two live samples in the same standing space. Positive angles turn right."""
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time
from contextlib import closing
from screen_height import head


def wrap(angle):
    return (angle + 180) % 360 - 180


def bearing(point, origin):
    x, z = point[0]-origin[0], point[2]-origin[2]
    if math.hypot(x, z) < .01:
        raise ValueError
    return math.degrees(math.atan2(x, -z))


def sample(sock):
    space = sock.ask("universe")
    anchor = list(map(float, sock.ask("arrangedfrom").split()[1:5]))
    eye = head(sock)
    hidden = set(map(int, sock.ask("concealed").split()[1:]))
    panels = {}
    for entry in sock.ask("screens").split()[2:]:
        n = entry.split(":")[0]
        if int(n) in hidden:
            continue
        state = sock.ask("get " + n).split()
        if state[16] != "none":
            continue
        nx, nz = float(state[10]), float(state[12])
        if math.hypot(nx, nz) < .001:
            raise ValueError
        panels[n] = [*map(float, state[1:4]), math.degrees(math.atan2(-nx, nz))]
    if not panels or len(anchor) != 4 or sock.ask("universe") != space:
        raise ValueError
    if not all(math.isfinite(v) for row in [anchor, *panels.values()] for v in row):
        raise ValueError
    return dict(space=space, anchor=anchor, eye=eye, panels=panels, at=time.monotonic())


def changes(a, b):
    if (a["space"] != b["space"] or a["panels"].keys() != b["panels"].keys()
            or not 0 <= b["at"]-a["at"] <= 900):
        raise ValueError
    ref, now = a["anchor"], b["anchor"]
    turn = wrap(ref[3]-now[3])
    lines = [f"Right positive. Reference turn {turn:+.2f}°, horizontal shift "
             f"{100*math.hypot(now[0]-ref[0],now[2]-ref[2]):.1f} cm, "
             f"head turn {wrap(a['eye'][3]-b['eye'][3]):+.2f}°"]
    for n, old in a["panels"].items():
        new = b["panels"][n]
        shift = wrap(bearing(new, ref)-bearing(old, ref))
        relative = wrap(bearing(new, now)-bearing(old, ref)-turn)
        lines.append(f"Screen {n}  bearing from original reference {shift:+.2f}°, "
                     f"bearing within layout {relative:+.2f}°, facing change {wrap(new[3]-old[3]):+.2f}°, "
                     f"height change {100*(new[1]-old[1]):+.1f} cm")
    return lines


def main(action):
    path = Path(os.environ["XDG_RUNTIME_DIR"])/"framefix-placement.json"
    if action == "clear":
        path.unlink(missing_ok=True)
        return
    sys.path.insert(0, str(Path.home()/".local/share/frametop/releases/current/layout"))
    import ft_layout
    with closing(ft_layout.screens_socket()) as sock:
        current = sample(sock)
    if action == "before":
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as f:
            json.dump(current, f, allow_nan=False)
        os.replace(f.name, path)
        print(f"Baseline saved for {len(current['panels'])} free screens. Compare within 15 minutes.")
    else:
        print(*changes(json.loads(path.read_text()), current), sep="\n")
        path.unlink()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in {"before", "after", "clear"}:
        sys.exit("Usage: python3 placement_check.py before|after|clear")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, IndexError, RuntimeError, KeyError):
        sys.exit("INCONCLUSIVE — check tracking, visible screens and baseline. Repeat before and after.")
