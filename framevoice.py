#!/usr/bin/python3
"""Deterministic host commands invoked by Frametop Voice."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HOME = Path.home()
ROOT = HOME / ".local/share/frametop/releases/current"
FLOAT = str(ROOT / "float/ft-float")
LAYOUT = str(ROOT / "layout/ft-layout")
CONFIG = HOME / ".config/frametop-voice.json"
APPS = {"browser": "org.chromium.Chromium", "files": "org.kde.dolphin",
        "obsidian": "md.obsidian.Obsidian", "remote desktop": "com.thincast.client",
        "godot": "org.godotengine.Godot"}
SCRIPT = str(Path(__file__).resolve())
FIXED = {
    "hide screens": [SCRIPT, "visibility", "hide"],
    "show screens": [SCRIPT, "visibility", "show"],
    "hide second screen": [LAYOUT, "hide", "2"],
    "show second screen": [LAYOUT, "show", "2"],
    "float window": [FLOAT, "float", "active"],
    "dock window": [FLOAT, "dock", "active"],
    "volume up": ["wpctl", "set-volume", "-l", "1", "@DEFAULT_AUDIO_SINK@", "5%+"],
    "volume down": ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "5%-"],
    "mute": ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"],
    "unmute": ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"],
}

def output(*args):
    return sp.check_output(args, text=True, timeout=7).strip()

def route(text, desktop=False):
    key = " ".join(text.lower().strip(" .!?,").split())
    helper = str(Path(__file__).with_name("assistant.py").resolve())
    if key in ("cancel codex", "interrupt codex"):
        return ["systemctl", "--user", "stop", "framefix-codex.service"]
    if key == "show transcript":
        return [FLOAT, "run", helper, "show"]
    if key.startswith("codex "):
        return [FLOAT, "run", helper, "ask", text.strip().split(None, 1)[1]]
    if key.startswith("project "):
        return [helper, "switch", key.split(" ", 1)[1]]
    if key in FIXED:
        return FIXED[key]
    verb, _, name = key.partition(" ")
    if verb in ("open", "close") and name in APPS:
        app = APPS[name]
        if verb == "open":
            return [FLOAT, "launch", app]
        wins = json.loads(output(FLOAT, "spotlist").removeprefix("ok "))
        ids = [w["id"] for w in wins if w["app"].removesuffix(".desktop") == app]
        if len(ids) == 1:
            return [FLOAT, "close", ids[0]]
    if verb == "workspace":
        layouts = json.loads((HOME / ".config/frametop-layout.json").read_text())["layouts"]
        matches = [n for n in layouts if n.lower() == name]
        if len(matches) == 1:
            return [LAYOUT, "use", matches[0]]
    if key in ("play media", "pause media"):
        if not desktop:
            return [FLOAT, "run", str(Path(__file__).resolve()), "media", key]
        players = [p for p in output("qdbus6").split() if p.startswith("org.mpris.MediaPlayer2.")]
        if len(players) == 1:
            return ["qdbus6", players[0], "/org/mpris/MediaPlayer2",
                    "org.mpris.MediaPlayer2.Player." + verb.title()]
    raise ValueError("Unknown or ambiguous command")

def configure(enable):
    data = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    prefix = [str(Path(__file__).resolve()), "command"]
    commands = [c for c in data.get("commands", []) if c.get("run", [])[:2] != prefix]
    if enable:
        commands.append({"say": ["frame"], "run": prefix})
        for phrase in [*FIXED, "open", "close", "workspace", "project", "codex",
                       "cancel codex", "interrupt codex", "show transcript", "play media", "pause media"]:
            commands.append({"say": [phrase], "run": prefix + [phrase]})
        data.setdefault("wake_word", True)
        data.setdefault("wake_phrases", ["HEY FRAME"])
        data.setdefault("sounds", True)
    data["commands"] = commands
    with tempfile.NamedTemporaryFile("w", dir=CONFIG.parent, delete=False) as f:
        json.dump(data, f, indent=2)
    os.replace(f.name, CONFIG)

if __name__ == "__main__":
    match sys.argv[1:]:
        case ["enable"] | ["disable"]:
            configure(sys.argv[1] == "enable")
        case ["media", action] if action in ("play media", "pause media"):
            sp.run(route(action, desktop=True), check=True, timeout=7)
        case ["visibility", action] if action in ("hide", "show"):
            sys.path.insert(0, str(ROOT / "layout"))
            import ft_layout
            print(ft_layout.screens_socket().ask(action))
        case ["command", *words] if words:
            text = " ".join(words)
            try:
                sp.run(route(text), check=True, timeout=30)
            except (ValueError, OSError, KeyError, sp.SubprocessError) as e:
                print(e, file=sys.stderr)
                sp.run(["notify-send", "Framefix", "Command unavailable or ambiguous"])
                sys.exit(1)
        case _:
            sys.exit("Use enable, disable or command TEXT")
