"""Keep desktop panels tucked away when opening a floating application."""
import json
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
        return [FLOAT, "run", "/usr/bin/python3", str(sheet.HERE / "sheet.py")]
    return [FLOAT, "launch", app]

def windows(app):
    reply = sp.check_output([FLOAT, "spotlist"], text=True, timeout=6)
    entries = json.loads(reply.removeprefix("ok "))
    if app == SHEET:
        return [w for w in entries if w["title"] == sheet.TITLE]
    return [w for w in entries
            if w["app"].removesuffix(".desktop") == app]

def visibility(sock, action, layout):
    if action == "show":
        for i, screen in enumerate(layout.get("screens", []), 1):
            if not screen.get("hidden"):
                sock.ask(f"reveal {i}")
    return sock.ask(action)

def open_app(sock, app, layout):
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
    panel = win["panel"]
    if not panel:
        raise ValueError("No panel assigned")
    if sock.ask("state").startswith("ok always 1 "):
        for i in range(1, len(layout.get("screens", [])) + 1):
            sock.ask(f"conceal {i}")
    if win["floating"]:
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
    elif action == "open":
        print(open_app(sock, sys.argv[2], layout))
