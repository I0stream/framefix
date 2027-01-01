"""Keep desktop panels tucked away when opening a floating application."""
from contextlib import closing
import json
import math
from pathlib import Path
import subprocess as sp
import sys
import time
import sheet
from screen_height import WORKSPACE, head, save_reference, verify_reopen

ROOT = Path.home() / ".local/share/frametop/releases/current"
FLOAT = str(ROOT / "float/ft-float")

BROWSER = "org.chromium.Chromium"
SHEET = "framefix-commands"

def launch_args(app, center=False):
    if app == BROWSER:
        from browser_tabs import PROFILE as profile
        return [FLOAT, "run", "/usr/bin/flatpak", "run", BROWSER, f"--user-data-dir={profile}"]
    if app == SHEET:
        if not center:
            return [FLOAT, "launch", sheet.VIEWER.stem, "screen=1"]
        return [FLOAT, "run", "/usr/bin/python3", str(sheet.HERE / "sheet.py"), "--viewer"]
    return [FLOAT, "launch", app]

def windows(app):
    reply = sp.check_output([FLOAT, "spotlist"], text=True, timeout=6)
    entries = json.loads(reply.removeprefix("ok "))
    if app == SHEET:
        return [w for w in entries if w["title"] == sheet.TITLE and w["class"] == "org.qt-project.qml"]
    return [w for w in entries
            if w["app"].removesuffix(".desktop") == app]

STARTERS = ("org.kde.konsole", BROWSER, "org.godotengine.Godot")

def reopen_workspace(layout):
    if WORKSPACE in layout.get("layouts", {}):
        import workspace
        profile = layout.get("profiles", {}).get(WORKSPACE, {})
        if profile:
            workspace.restore(profile, windows, launch_args, FLOAT)
        sp.run([ROOT / "layout/ft-layout", "open", WORKSPACE], check=True, timeout=60)
        return
    for app in STARTERS:
        if not windows(app):
            sp.run(launch_args(app), check=True, timeout=8)

def reopen_visible(ft, layout):
    running = ft.backend() == "screens" and ft.desktop_running()
    reopen_workspace(layout)
    if running:
        # Clear the global hide switch without revealing individually hidden screens.
        with closing(ft.screens_socket()) as sock:
            sock.ask("show")
        verify_reopen(ft, layout)


def visibility(sock, action, layout):
    if action == "show":
        for i, screen in enumerate(layout.get("screens", []), 1):
            if not screen.get("hidden"):
                sock.ask(f"reveal {i}")
    return sock.ask(action)

# Frametop 0.4.2 reserves screen 190 for Steam's dashboard tile.
# The sidebar follows that tile. Leave the dashboard itself open.
PANEL_ACTIONS = {
    "one": ("reveal 1", "conceal 2", "show"),
    "both": ("reveal 1", "reveal 2", "show"),
    "hide-steam": ("conceal 190",),
    "show-steam": ("reveal 190",),
}

def level_panel(sock, panel):
    state = sock.ask(f"get {panel}").split()
    if state[16] == "none":
        # The last rotation column is the panel normal. Keep its horizontal
        # heading even if the user tilted the panel while moving it.
        nx, nz = float(state[10]), float(state[12])
        if math.hypot(nx, nz) > .001:
            yaw = math.degrees(math.atan2(nx, nz))
            sock.ask(f"place {panel} {' '.join(state[1:4])} {yaw:.3f} 0 0")
    if state[16] in ("none", "tiled") and float(state[15]) == 0:
        sock.ask(f"curve {panel} on")

def level_windows(sock, layout):
    targets = set(range(1, len(layout.get("screens", [])) + 1))
    entries = json.loads(sp.check_output([FLOAT, "spotlist"], text=True, timeout=6).removeprefix("ok "))
    targets.update(w["panel"] for w in entries if w["floating"] and w["panel"])
    for panel in sorted(targets):
        try:
            level_panel(sock, panel)
        except RuntimeError as error:
            print(error, file=sys.stderr)  # A window may have closed since spotlist.

def panel_action(sock, action, ft=None):
    for command in PANEL_ACTIONS[action]:
        sock.ask(command)
    if ft is not None and action in ("one", "both"):
        remember_screens(ft, action)


def place_second_right(sock):
    first, second = (sock.ask(f"get {n}").split() for n in (1, 2))
    if second[16] != "none":
        return
    ex, _, ez, _ = head(sock)
    dx, dz = float(first[1]) - ex, float(first[3]) - ez
    radius = math.hypot(dx, dz)
    if radius < .1:
        raise RuntimeError("Move the first desktop away before adding another")
    # Centre both panels on the same horizontal circle, independent of head yaw.
    gap = .12
    angle = (float(first[13]) / 2 + gap + float(second[13]) / 2) / radius
    yaw = math.atan2(-dx, -dz) - angle
    x, z = ex - radius * math.sin(yaw), ez - radius * math.cos(yaw)
    sock.ask(f"place 2 {x:.5f} {first[2]} {z:.5f} {math.degrees(yaw):.4f} 0 0")
    sock.ask(f"curve 2 {radius:.5f}")


def select_screens(sock, action, ft):
    if action == "both":
        place_second_right(sock)
    panel_action(sock, action, ft)
    level_panel(sock, 1)


def remember_screens(ft, action):
    layout = ft.load_layout()
    screens = layout.setdefault("screens", [])
    if ft.screen_count(layout) < 2:
        return
    while len(screens) < 2:
        screens.append({})
    screens[0].pop("hidden", None)
    if action == "one":
        screens[1]["hidden"] = True
    else:
        screens[1].pop("hidden", None)

    # Frametop reapplies profile visibility after loading the arrangement.
    name = ft.start_profile(layout)
    if name:
        profile = layout.setdefault("profiles", {}).setdefault(name, {})
        hidden = [n for n in profile.get("hidden", []) if n not in (1, 2)]
        profile["hidden"] = ([2] if action == "one" else []) + hidden
    ft.save_layout(layout)


def set_sheet_mode(win, floating):
    """Wait for the same window to move before revealing or positioning its panel."""
    if win["floating"] == floating:
        return win
    sp.run([FLOAT, "float" if floating else "dock", win["id"]], check=True, timeout=6)
    for _ in range(24):
        time.sleep(.1)
        for current in windows(SHEET):
            if current["id"] == win["id"] and current["floating"] == floating and current["panel"]:
                return current
    raise ValueError("The command sheet did not reach the requested display")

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
    sock.ask(f"place {panel} {x:.4f} {float(y)-.08:.4f} {z:.4f} {float(heading):.2f} 0 0")

def open_app(sock, app, layout, center=False):
    matches = windows(app)
    if not matches:
        sp.run(launch_args(app, center), check=True, timeout=8)
        for _ in range(40):
            time.sleep(.25)
            matches = windows(app)
            if matches and matches[0]["panel"] and (matches[0]["floating"] or (app == SHEET and not center)):
                break
    if not matches:
        raise ValueError("Application did not open")
    win = max(matches, key=lambda w: w["activeAt"])
    sp.run([FLOAT, "activate", win["id"]], check=True, timeout=6)
    if app == SHEET:
        win = set_sheet_mode(win, center)
        if not center and win["panel"]:
            sock.ask(f"reveal {win['panel']}")
            return sock.ask("show")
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
    if win["floating"]:
        level_panel(sock, panel)
    return sock.ask("show")

if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "layout"))
    import ft_layout
    action = sys.argv[1]
    if action == "save":
        import workspace
        save_reference(ft_layout)
        sp.run([ROOT / "layout/ft-layout", "save", WORKSPACE], check=True, timeout=60)
        if not workspace.save(ft_layout.load_layout()["profiles"][WORKSPACE], windows):
            import feedback
            feedback.tell("Layout saved. Some tabs may need app recovery", "error")
            sys.exit(12)
        sys.exit(0)
    layout = ft_layout.load_layout()
    if action == "reopen":
        reopen_visible(ft_layout, layout)
        sys.exit(0)
    sock = ft_layout.screens_socket()
    if action == "level":
        level_windows(sock, layout)
    elif action in ("one", "both"):
        select_screens(sock, action, ft_layout)
    elif action in PANEL_ACTIONS:
        panel_action(sock, action, ft_layout)
    elif action in ("hide", "show"):
        print(visibility(sock, action, layout))
    elif action in ("open", "center"):
        print(open_app(sock, sys.argv[2], layout, center=action == "center"))
