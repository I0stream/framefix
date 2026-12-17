"""Answer a visible Codex approval in the active Frametop Konsole tab."""
import os
from pathlib import Path
import re
import socket
import sys
import xml.etree.ElementTree as ET

import dbus
import panels

KONSOLE = "org.kde.konsole"
SESSION = KONSOLE + ".Session"
WINDOW = KONSOLE + ".Window"
WIDGET = "org.qtproject.Qt.QWidget"

def shortcut(text, answer):
    # Match the one-time option only. Never select a persistent allow rule.
    lines = [line.strip() for line in text.splitlines() if line.strip()][-16:]
    yes = [i for i, line in enumerate(lines)
           if re.fullmatch(r"[›❯> ]*1\. Yes, proceed \(y\)", line, re.I)]
    no = [(i, m[1].lower()) for i, line in enumerate(lines)
          if (m := re.fullmatch(r"[›❯> ]*\d+\. No, and tell Codex what to do differently \((esc|n)\)", line, re.I))]
    if len(yes) != 1 or len(no) != 1 or yes[0] >= no[0][0]:
        return None
    tail = lines[no[0][0]+1:]
    if any(not re.fullmatch(r"Press enter to confirm or esc to cancel\.?", line, re.I)
           for line in tail):
        return None
    return {"yes": "y", "no": {"esc": "\x1b", "n": "n"}[no[0][1]]}.get(answer)

def connection(pid):
    # The voice service is on the host bus. Use only the nested desktop's bus.
    proc = Path("/proc") / str(pid)
    if proc.stat().st_uid != os.getuid() or (proc/"comm").read_text().strip() != "konsole":
        return None
    env = dict(v.split(b"=", 1) for v in (proc/"environ").read_bytes().split(b"\0") if b"=" in v)
    address = env.get(b"DBUS_SESSION_BUS_ADDRESS", b"")
    if (env.get(b"XDG_RUNTIME_DIR") != f"/run/user/{os.getuid()}/frametop".encode()
            or not address.startswith(b"unix:")):
        return None
    bus = dbus.bus.BusConnection(os.fsdecode(address))
    name = bus.get_name_owner(f"{KONSOLE}-{pid}")
    if bus.get_object("org.freedesktop.DBus", "/org/freedesktop/DBus").GetConnectionUnixProcessID(
            name, dbus_interface="org.freedesktop.DBus", timeout=1) != pid:
        return None
    return bus, name

def active(bus, name):
    def obj(path):
        return bus.get_object(name, path, introspect=False)
    tree = ET.fromstring(obj("/Windows").Introspect(dbus_interface=dbus.INTROSPECTABLE_IFACE, timeout=1))
    for node in tree.findall("node"):
        number = node.get("name", "")
        if not number.isdecimal():
            continue
        window = obj("/konsole/MainWindow_" + number)
        if not window.Get(WIDGET, "isActiveWindow", dbus_interface=dbus.PROPERTIES_IFACE, timeout=1):
            continue
        tab = obj("/Windows/" + number).currentSession(dbus_interface=WINDOW, timeout=1)
        session = dbus.Interface(obj(f"/Sessions/{int(tab)}"), SESSION)
        pid = int(session.foregroundProcessId(timeout=1))
        if pid > 0 and (Path("/proc")/str(pid)/"comm").read_text().strip() == "codex":
            yield number, int(tab), pid, session

def target():
    pids = {int(w["pid"]) for w in panels.windows(KONSOLE) if w["panel"] and not w["minimized"]}
    choices = []
    for pid in pids:
        conn = connection(pid)
        if conn:
            for number, tab, foreground, session in active(*conn):
                choices.append(((pid, number, tab, foreground), session, conn))
    if len(choices) != 1:
        raise ValueError("No unique active Codex tab")
    return choices[0]

def focused_panel(identity, conn):
    pid, number, _, _ = identity
    bus, name = conn
    window = bus.get_object(name, "/konsole/MainWindow_" + number, introspect=False)
    title = str(window.Get(WIDGET, "windowTitle", dbus_interface=dbus.PROPERTIES_IFACE, timeout=1))
    matches = [w for w in panels.windows(KONSOLE) if w["pid"] == pid and w["panel"]
               and not w["minimized"] and title and w["title"] in (title, title + " — Konsole")]
    if len(matches) != 1:
        raise ValueError("Ambiguous panel")
    return matches[0]["panel"]

def ready(state, panel):
    return bool(re.fullmatch(rf"ok focus={int(panel)} typing=desktop keys=- mods=(?:-|NumLock) lost=- waiting=-",state))

def keypress(sock, panel, key):
    # The installed Frametop keyboard relay uses Linux evdev codes.
    code = {"y":21, "n":49, "\x1b":1}[key]
    sock.send(b"keys")
    if not ready(sock.recv(512).decode(),panel):
        raise ValueError("Keyboard focus changed")
    sock.send(f"key {code} 1".encode())
    sock.send(f"key {code} 0".encode())

def respond(answer):
    identity, session, conn = target()
    text = str(session.getAllDisplayedText(False, timeout=1))
    key = shortcut(text, answer)
    if not key:
        raise ValueError("No matching confirmation")
    panel = focused_panel(identity, conn)
    current = list(active(*conn))
    if (len(current) != 1 or current[0][:3] != identity[1:]
            or str(session.getAllDisplayedText(False, timeout=1)) != text):
        raise ValueError("Prompt changed")
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
        sock.settimeout(.5)
        sock.bind("")
        sock.connect("\0ft_screens")
        keypress(sock, panel, key)

if __name__ == "__main__":
    try:
        respond(sys.argv[1])
    except ValueError as exc:
        sys.exit({"No unique active Codex tab": 10, "No matching confirmation": 11,
                  "Prompt changed": 12, "Ambiguous panel": 13, "Keyboard focus changed": 14}.get(str(exc), 15))
    except Exception:
        sys.exit(15)
