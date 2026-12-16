"""Keep desktop panels tucked away when opening a floating application."""
import json
import math
from pathlib import Path
import subprocess as sp
import sys
import time
import sheet

ROOT = Path.home() / ".local/share/frametop/releases/current"
FLOAT = str(ROOT / "float/ft-float")

BROWSER = "org.chromium.Chromium"
SHEET = "framefix-commands"

def launch_args(app):
    if app == BROWSER:
        profile = Path.home() / ".var/app" / BROWSER / "config/framefix-frametop"
        return [FLOAT, "run", "/usr/bin/flatpak", "run", BROWSER, f"--user-data-dir={profile}"]
    if app == SHEET:
        return [FLOAT, "run", "/usr/bin/python3", str(sheet.HERE / "sheet.py"), "--viewer"]
    return [FLOAT, "launch", app]

def windows(app):
    reply = sp.check_output([FLOAT, "spotlist"], text=True, timeout=6)
    entries = json.loads(reply.removeprefix("ok "))
    if app == SHEET:
        return [w for w in entries if w["title"] == sheet.TITLE and w["class"] == "org.qt-project.qml"]
    return [w for w in entries
            if w["app"].removesuffix(".desktop") == app]

def visibility(sock, action, layout):
    if action == "show":
        for i, screen in enumerate(layout.get("screens", []), 1):
            if not screen.get("hidden"):
                sock.ask(f"reveal {i}")
    return sock.ask(action)

def float_sheet(win):
    """If the user docked the sheet, wait for its own output before moving it."""
    if win["floating"]:
        return win
    sp.run([FLOAT, "float", win["id"]], check=True, timeout=6)
    for _ in range(24):
        time.sleep(.1)
        for current in windows(SHEET):
            if current["id"] == win["id"] and current["floating"] and current["panel"]:
                return current
    raise ValueError("The command sheet did not acquire a floating panel")

def position_sheet(sock, panel, center):
    # Frametop uses degrees about +Y and looks down -Z at zero yaw.
    state = sock.ask(f"get {panel}").split()
    tiled = state[16] == "tiled"
    if not (tiled or center):
        return
    if tiled:
        sock.ask(f"anchor {panel} off")
    try:
        _, x, y, z, heading = sock.ask("head").split()
    except RuntimeError:
        if center:
            raise
        return  # Tracking unavailable. Leave the panel free to move.
    yaw = math.radians(float(heading))
    x = float(x) - 0.95 * math.sin(yaw)
    z = float(z) - 0.95 * math.cos(yaw)
    sock.ask(f"place {panel} {x:.4f} {float(y)-.08:.4f} {z:.4f} {float(heading):.2f} -5 0")

def open_app(sock, app, layout, center=False):
    matches = windows(app)
    if not matches:
        sp.run(launch_args(app), check=True, timeout=8)
        for _ in range(40):
            time.sleep(.25)
            matches = windows(app)
            if matches and matches[0]["floating"]:
                break
    if not matches:
        raise ValueError("Application did not open")
    win = max(matches, key=lambda w: w["activeAt"])
    sp.run([FLOAT, "activate", win["id"]], check=True, timeout=6)
    if app == SHEET:
        win = float_sheet(win)
    panel = win["panel"]
    if not panel:
        raise ValueError("No panel assigned")
    if app != SHEET and sock.ask("state").startswith("ok always 1 "):
        for i in range(1, len(layout.get("screens", [])) + 1):
            sock.ask(f"conceal {i}")
    if app == SHEET:
        if panel <= len(layout.get("screens", [])):
            raise ValueError("Refusing to move a desktop screen")
        position_sheet(sock, panel, center)
    elif win["floating"]:
        tiles = sock.ask("tiles").removeprefix("ok ").split(";")
        if any(tile.strip().startswith(f"{panel} ") for tile in tiles):
            sock.ask(f"stay {panel} on")
    else:
        sock.ask(f"reveal {panel}")
    return sock.ask("show")

if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "layout"))
    import ft_layout
    sock = ft_layout.screens_socket()
    layout = ft_layout.load_layout()
    action = sys.argv[1]
    if action in ("hide", "show"):
        print(visibility(sock, action, layout))
    elif action in ("open", "center"):
        print(open_app(sock, sys.argv[2], layout, center=action == "center"))
