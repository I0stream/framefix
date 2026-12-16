"""Find a controllable MPRIS session across SteamOS and its nested Plasma desktops."""
import json
import os
from pathlib import Path
import subprocess as sp

TRACKS = {
    "Next": ("next", "next song", "next track", "skip", "skip song", "skip track",
             "skip this song", "skip to the next song", "play the next song",
             "play next song", "next song on spotify", "spotify next", "go to the next song"),
    "Previous": ("previous", "previous song", "previous track", "last song",
                 "go back a song", "play the previous song", "play previous song",
                 "previous song on spotify", "spotify previous", "go to the previous song"),
}
TRACK_ACTION = {phrase: action for action, phrases in TRACKS.items() for phrase in phrases}

PATH = "/org/mpris/MediaPlayer2"
PLAYER = "org.mpris.MediaPlayer2.Player"

def buses():
    uid = os.getuid()
    yield f"unix:path=/run/user/{uid}/bus"
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if proc.stat().st_uid != uid or (proc/"comm").read_text().strip() != "plasmashell":
                continue
            values = (proc/"environ").read_bytes().split(b"\0")
            for value in values:
                if value.startswith(b"DBUS_SESSION_BUS_ADDRESS=unix:"):
                    yield os.fsdecode(value.split(b"=", 1)[1])
        except OSError:
            continue

def query(*args):
    return sp.check_output(args, timeout=2, text=True, stderr=sp.DEVNULL)

def sessions(action):
    for address in dict.fromkeys(buses()):
        try:
            names = query("qdbus6", "--bus", address).split()
        except sp.SubprocessError:
            continue
        for name in names:
            if not name.startswith("org.mpris.MediaPlayer2."):
                continue
            base = ["busctl", "--address=" + address]
            def prop(key):
                return json.loads(query(*base, "--json=short", "get-property",
                                        name, PATH, PLAYER, key))["data"]
            try:
                if prop("CanGo" + action if action in TRACKS else "Can" + action):
                    yield name.lower(), prop("PlaybackStatus"), base + ["call", name, PATH, PLAYER, action]
            except (sp.SubprocessError, ValueError, KeyError):
                continue

def command(text):
    verb, _, target = text.partition(" ")
    action = TRACK_ACTION.get(text) or {"pause": "Pause", "play": "Play", "resume": "Play"}[verb]
    players = list(sessions(action))
    if "spotify" in text.split():
        native = [p for p in players if "spotify" in p[0]]
        players = native or [p for p in players if "chromium" in p[0] or "chrome" in p[0]]
    wanted = ("Playing",) if action != "Play" else ("Paused", "Stopped")
    candidates = [p for p in players if p[1] in wanted]
    if action in TRACKS and not candidates:
        candidates = [p for p in players if p[1] == "Paused"]
    if len(candidates) != 1:
        raise ValueError("No unique media session for that action")
    return candidates[0][2]
