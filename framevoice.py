#!/usr/bin/python3
"""Deterministic host commands invoked by Frametop Voice."""
import json
import re
import socket
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import feedback
import playback
import phrases

HOME = Path.home()
ROOT = HOME / ".local/share/frametop/releases/current"
FLOAT = str(ROOT / "float/ft-float")
LAYOUT = str(ROOT / "layout/ft-layout")
CONFIG = HOME / ".config/frametop-voice.json"
APPS = {"browser": "org.chromium.Chromium", "files": "org.kde.dolphin",
        "obsidian": "md.obsidian.Obsidian", "remote desktop": "com.thincast.client",
        "godot": "org.godotengine.Godot"}
SCRIPT = str(Path(__file__).resolve())
PANELS = str(Path(SCRIPT).with_name("panels.py"))
CAPTURE = str(Path(SCRIPT).with_name("capture.py"))
CONFIRM = str(Path(SCRIPT).with_name("confirm.py"))
MEDIA = [verb + suffix for verb in ("pause", "play", "resume")
         for suffix in ("", " media", " music", " spotify")]
OCCLUSION_OFF = [str(Path(SCRIPT).parent / "occlusion/session"), "off"]
WAKE_OFF = [str(ROOT / "voice/ft-voice"), "wake", "off"]
FIXED = {
    "stop listening": WAKE_OFF,
    "dictate": [sys.executable, SCRIPT, "begin-dictation"],
    "occlusion off": OCCLUSION_OFF,
    "turn off occlusion": OCCLUSION_OFF,
    "stop hand tracking": OCCLUSION_OFF,
    "yes": [sys.executable, CONFIRM, "yes"],
    "no": [sys.executable, CONFIRM, "no"],
    "center commands": [sys.executable, PANELS, "center", "framefix-commands"],
    "centre commands": [sys.executable, PANELS, "center", "framefix-commands"],
    "show commands": [sys.executable, PANELS, "open", "framefix-commands"],
    "open command sheet": [sys.executable, PANELS, "open", "framefix-commands"],
    "save workspace": [sys.executable, PANELS, "save"],
    "close workspace": [sys.executable, PANELS, "hide"],
    "reopen workspace": [sys.executable, PANELS, "reopen"],
    "level windows": [sys.executable, PANELS, "level"],
    "one screen": [sys.executable, PANELS, "one"],
    "both screens": [sys.executable, PANELS, "both"],
    "hide steam window": [sys.executable, PANELS, "hide-steam"],
    "show steam window": [sys.executable, PANELS, "show-steam"],
    "hide screens": [sys.executable, PANELS, "hide"],
    "show screens": [sys.executable, PANELS, "show"],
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

def route(text):
    key = " ".join(text.lower().strip(" .!?,").split())
    if key in ("open codex", "open codex voice"):
        terminal = [FLOAT, "run", "/usr/bin/konsole", "--separate", "-e"]
        if key.endswith(" voice"):
            return terminal + [sys.executable, str(Path(SCRIPT).with_name("codex_voice.py"))]
        return terminal + [str(HOME / ".local/bin/codex"), "-C", str(Path(SCRIPT).parent)]
    if key.startswith("dictate "):
        # Preserve Frametop's one-shot shortcut as literal text, never another command.
        return [str(ROOT / "voice/ft-voice"), "type", " ".join(text.split()[1:])]
    if key in ("yes", "no"):
        return FIXED[key]
    if key.split(" ", 1)[0] in ("yes", "no"):
        raise ValueError("Say only yes or no")
    helper = str(Path(__file__).with_name("assistant.py").resolve())
    if key in ("cancel codex", "interrupt codex"):
        return ["systemctl", "--user", "stop", "framefix-codex.service"]
    if key == "show transcript":
        return [FLOAT, "run", helper, "show"]
    if key.startswith("codex "):
        return [FLOAT, "run", helper, "ask", text.strip().split(None, 1)[1]]
    if key.startswith("project "):
        return [helper, "switch", key.split(" ", 1)[1]]
    action, normalized = phrases.parse(text)
    if action:
        return [sys.executable, CAPTURE, action]
    if key.split(" ", 1)[0] in phrases.LEADS:
        key = normalized
    if key in ("yes", "no"):
        raise ValueError("Say only yes or no")
    if key in FIXED:
        return FIXED[key]
    verb, _, name = key.partition(" ")
    if name in ("chromium", "the browser", "chrome"):
        name = "browser"
    if verb in ("open", "close") and name in APPS:
        app = APPS[name]
        if verb == "open":
            return [sys.executable, PANELS, "open", app]
        wins = json.loads(output(FLOAT, "spotlist").removeprefix("ok "))
        ids = [w["id"] for w in wins if w["app"].removesuffix(".desktop") == app]
        if len(ids) == 1:
            return [FLOAT, "close", ids[0]]
    if verb == "workspace":
        layouts = json.loads((HOME / ".config/frametop-layout.json").read_text())["layouts"]
        matches = [n for n in layouts if n.lower() == name]
        if len(matches) == 1:
            return [LAYOUT, "use", matches[0]]
    if normalized in MEDIA or normalized in playback.TRACK_ACTION:
        return playback.command(normalized)
    raise ValueError("Unknown or ambiguous command")

def completion(command):
    # Only fixed text goes to the overlay. Never display a transcript or an argument.
    if command == FIXED["dictate"]:
        if (HOME / ".config/framefix/stick-dictation").is_file():
            return "Dictation requested · Click right stick to finish"
        return "Dictation requested · Right Ctrl to finish"
    if command == WAKE_OFF:
        return "Wake listening off · Use Voice settings to resume"
    if command == OCCLUSION_OFF:
        return "Framefix occlusion off"
    if command[:2] == [sys.executable, CONFIRM]:
        return "Yes sent" if command[-1] == "yes" else "No sent"
    if command[:2] == [FLOAT, "run"]:
        return "Codex request sent"
    if command[:2] == [sys.executable, PANELS]:
        return {"save": "Workspace saved", "reopen": "Workspace requested",
                "open": "Window opened", "center": "Command sheet centered",
                "one": "One screen", "both": "Both screens", "level": "Level command sent",
                "hide-steam": "Steam window hidden", "show-steam": "Steam window restored",
                "show": "Screens shown", "hide": "Screens hidden"}[command[2]]
    if command[0] == "busctl":
        return {"Pause": "Pause sent", "Play": "Play sent", "Next": "Next track requested",
                "Previous": "Previous track requested"}.get(command[-1], "Media command sent")
    if command[:2] == [LAYOUT, "use"]:
        return "Workspace selected"
    for name, args in FIXED.items():
        if args == command:
            return name.capitalize() + " · Done"
    return "Command sent"

def execute(text):
    try:
        command = route(text)
        if command[:2] == [sys.executable, CAPTURE]:
            import capture
            return capture.execute(command[-1])
        if command[:2] == [sys.executable, CONFIRM]:
            code = sp.run(command, timeout=8).returncode
            if code:
                feedback.tell({10: "Focus the Codex tab", 11: "No visible Codex approval",
                               12: "Approval changed", 13: "Konsole window unclear",
                               14: "Click Konsole and release keys"}.get(code, "Konsole unavailable"), "error")
                return 1
        elif command == WAKE_OFF:
            reply = json.loads(output(*WAKE_OFF))
            if not reply.get("ok") or reply.get("wake_enabled") is not False:
                raise ValueError("Voice did not confirm wake off")
        elif command == FIXED["save workspace"]:
            result = sp.run(command, timeout=70)
            if result.returncode == 12:
                return 0  # panels already reported partial capture
            result.check_returncode()
        else:
            sp.run(command, check=True, timeout=70)
    except (ValueError, OSError, KeyError, sp.SubprocessError):
        feedback.tell("Command failed or unclear", "error")
        return 1
    feedback.tell(completion(command))
    return 0

def configure(enable, wake=None):
    data = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    prefix = [str(Path(__file__).resolve()), "command"]
    commands = [c for c in data.get("commands", []) if c.get("run", [])[:2] != prefix]
    if enable:
        if wake is not None:
            if not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)*", wake) or len(wake) > 48:
                raise ValueError("Use English words")
            data["wake_phrases"] = list(dict.fromkeys([wake.upper(), *data.get("wake_phrases", [])[1:]]))
        for phrase in data.get("wake_phrases", ["XBOX"]):
            commands.append({"say": [phrase.lower()], "run": prefix})
        for phrase in [*FIXED, "open", "close", "workspace", "project", "codex",
                       "cancel codex", "interrupt codex", "show transcript", *MEDIA, *phrases.LEADS, "next", "previous", "skip", "last", "spotify"]:
            commands.append({"say": [phrase], "run": prefix + [phrase]})
        data.setdefault("wake_word", True)
        if "wake_phrases" not in data:
            data["wake_phrases"] = ["XBOX"]
            data.setdefault("advanced", {}).setdefault("wake", {}).setdefault("boost", 1.575)
        data.setdefault("sounds", True)
    data["commands"] = commands
    with tempfile.NamedTemporaryFile("w", dir=CONFIG.parent, delete=False) as f:
        json.dump(data, f, indent=2)
    os.replace(f.name, CONFIG)

if __name__ == "__main__":
    match sys.argv[1:]:
        case ["begin-dictation"]:
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as client:
                client.settimeout(1)
                client.sendto(b"start framefix", "\0frametop_voice")
        case ["enable"] | ["disable"]:
            configure(sys.argv[1] == "enable")
        case ["command", *words] if words:
            sys.exit(execute(" ".join(words)))
        case _:
            sys.exit("Use enable, disable or command TEXT")
