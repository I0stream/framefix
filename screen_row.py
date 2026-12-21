#!/usr/bin/python3
"""Session-only screen controls for the Frametop screens backend."""
import json
import menu_layout
import screen_height
import math
import subprocess
import sys
from pathlib import Path

DISTANCE = 1.524
GAP = .08


def arrange(ft, sock, main, action, profile=None, layout=None):
    entries = sock.ask("screens").split()[2:]
    widths = {}
    for entry in entries:
        number, pixels, metres = entry.split(":")
        if pixels.startswith("0x"):
            raise RuntimeError("Desktop is still starting")
        widths[int(number)] = float(metres)
    if main not in widths or len(widths) > 3:
        raise RuntimeError("Expected one to three screens including the primary")
    order = [main] + sorted(widths.keys() - {main})
    hidden = set(map(int, sock.ask("concealed").split()[1:]))
    visible = [n for n in order if n not in hidden]
    saved = None
    heights = screen_height.heights(layout or {}) if action == "reset" else {}
    if action == "reset" and profile and profile.exists():
        saved = json.loads(profile.read_text())
        if saved.get("version") == 2:
            heights = {int(k): v for k, v in saved["eye_height"].items()}
            if not all(math.isfinite(v) for v in heights.values()):
                raise ValueError("Invalid saved screen height")
            saved = saved["menu"]
        visible = [n for n in order if str(n) in saved]
        if main not in visible or len(visible) != len(saved):
            raise ValueError("Saved menu layout does not match desktop outputs")
    elif action == "save":
        if main not in visible:
            raise ValueError("Show the primary screen before saving")
    elif action in ("reset", "standard"):
        visible = order[:2]
    elif action == "add":
        spare = next((n for n in order if n in hidden), None)
        if spare is None or main in hidden:
            return False
        visible = [n for n in order if n in visible or n == spare]
    else:
        target = int(action)
        if target == main or main in hidden or target not in visible:
            return False
        visible.remove(target)

    if len(visible) == 3 and not saved:
        visible[0], visible[1] = visible[1], main
    # Unanchoring would persistently change Frametop's tile settings.
    centres = {}
    curved = set()
    for n in visible:
        state = sock.ask(f"get {n}").split()
        centres[n] = list(map(float, state[1:4]))
        if float(state[15]) > 0:
            curved.add(n)
        if state[16] != "none":
            raise RuntimeError(f"Choose In the Room for screen {n} first")
    head = screen_height.head(sock)
    eye, heading = head[:3], head[3]
    if action == "save":
        menu_layout.save({"version": 2,
                          "eye_height": {n: p[1]-eye[1] for n, p in centres.items()},
                          "menu": menu_layout.offsets(ft, menu_layout.current(), centres)}, profile)
        return True
    poses = {}
    if saved:
        try:
            origin, yaw = menu_layout.current()
            # Legacy menu files have no eye-relative heights. Never replay bar Y.
            relative = {k: (v[0], heights.get(int(k), 0), v[2]) for k, v in saved.items()}
            poses = menu_layout.targets(ft, ([origin[0], eye[1], origin[2]], yaw), relative, eye)
        except (OSError, ValueError, subprocess.CalledProcessError):
            print("Menu unavailable. Using the standard row.", file=sys.stderr)
    # Centre the row on the current heading. Every panel faces the eye at five feet.
    half = [widths[n] / (2 * DISTANCE) if n in curved else math.atan2(widths[n] / 2, DISTANCE)
            for n in visible]
    gap = GAP / DISTANCE
    edge = sum(half) + gap * (len(half) - 1) / 2
    for i, (n, angle) in enumerate(zip(visible, half)):
        yaw = heading + math.degrees(edge - angle)
        edge -= 2 * angle + gap
        x, y, z = ft.turn_yaw((0, 0, -DISTANCE), yaw)
        dy = heights.get(n, 0)
        pitch = math.degrees(math.atan2(dy, DISTANCE))
        px, py, pz, yaw, pitch = poses.get(n, (eye[0]+x, eye[1]+dy, eye[2]+z, yaw, pitch))
        sock.ask(f"place {n} {px:.5f} {py:.5f} {pz:.5f} {yaw:.4f} {pitch:.4f} 0")
        if n in curved and not poses:
            sock.ask(f"curve {n} {DISTANCE}")
        if not i:
            ft.arranged_round(sock, eye, heading)
        sock.ask(f"reveal {n}")
    for n in widths.keys() - set(visible):
        sock.ask(f"conceal {n}")
    sock.ask("show")
    ft.save_anchor(eye, heading)
    return True


if __name__ == "__main__":
    sys.path.insert(0, str(Path(sys.argv[1]) / "layout"))
    import ft_layout as ft
    if ft.backend() != "screens" or ft.quick_only() or ft.streams_only():
        sys.exit("Start the Frametop screens desktop first")
    layout = ft.load_layout()
    primary = ft.primary_screen(layout) + 1
    if sys.argv[2] == "primary":
        print(primary)
    else:
        client = ft.screens_socket()
        try:
            if not arrange(ft, client, primary, sys.argv[2], menu_layout.FILE, layout):
                sys.exit("No available screen. Configure up to three in Frametop Settings.")
        finally:
            client.close()
