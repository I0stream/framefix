"""Frametop standing space uses Y for height. Keep offsets relative to the eyes."""
import math
from contextlib import closing

WORKSPACE = "Framefix Resume Apps"


def head(sock):
    values = list(map(float, sock.ask("head").split()[1:5]))
    if len(values) != 4 or not all(map(math.isfinite, values)):
        raise RuntimeError("No valid headset pose")
    return values


def save_reference(ft):
    """Keep the original horizontal origin and yaw, even when looking at Save."""
    if ft.backend() != "screens" or ft.streams_only():
        return
    with closing(ft.screens_socket()) as sock:
        current = head(sock)
        try:
            anchor = list(map(float, sock.ask("arrangedfrom").split()[1:5]))
        except RuntimeError as error:
            if "not arranged yet" not in str(error):
                raise
            anchor = current
        if len(anchor) != 4 or not all(map(math.isfinite, anchor)):
            raise RuntimeError("Invalid arrangement reference")
        anchor[1] = current[1]
        sock.ask("arrangedfrom %.4f %.4f %.4f %.2f" % tuple(anchor))


def heights(layout):
    return {i: float(entry["pos"][1])
            for i, entry in enumerate(layout.get("layouts", {}).get(WORKSPACE, []), 1)
            if not entry.get("pin") and len(entry.get("pos", [])) == 3
            and math.isfinite(entry["pos"][1])}


def verify_reopen(ft, layout):
    """Recheck after resolution and app changes. Preserve the live panel axes."""
    offsets = heights(layout)
    if not offsets or ft.backend() != "screens" or ft.streams_only():
        return
    with closing(ft.screens_socket()) as sock:
        present = {int(item.split(":")[0]) for item in sock.ask("screens").split()[2:]}
        eye_y = head(sock)[1]
        for n in sorted(present & offsets.keys()):
            state = sock.ask(f"get {n}").split()
            target = eye_y + offsets[n]
            if state[16] != "none" or abs(float(state[2]) - target) <= .01:
                continue
            # get returns axis columns. pose takes three rows with translation last.
            state[2] = f"{target:.5f}"
            matrix = [state[k+i] for i in range(3) for k in (4, 7, 10, 1)]
            sock.ask(f"pose {n} " + " ".join(matrix))
            if abs(float(sock.ask(f"get {n}").split()[2]) - target) > .01:
                raise RuntimeError("Screen height did not settle after reopen")
