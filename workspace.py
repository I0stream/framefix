"""Private, on-demand context for the Framefix Resume Apps profile."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile
import time
import xml.etree.ElementTree as ET

import dbus
import confirm
import browser_tabs

STATE = Path.home() / ".local/state/framefix/workspace.json"
KONSOLE = confirm.KONSOLE
BROWSER = "org.chromium.Chromium"
UUID = r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}"
ERRORS = (OSError, ValueError, dbus.DBusException, ET.ParseError, sp.SubprocessError)


def interfaces(bus, name):
    root = bus.get_object(name, "/Windows")
    tree = ET.fromstring(root.Introspect(dbus_interface=dbus.INTROSPECTABLE_IFACE, timeout=1))
    for node in tree.findall("node"):
        number = node.get("name", "")
        if number.isdecimal():
            yield dbus.Interface(bus.get_object(name, "/Windows/" + number), confirm.WINDOW)


def thread_id(proc):
    # Only use an unambiguous thread ID. Never read a rollout or replay a command line.
    if (proc / "comm").read_text().strip() != "codex":
        return None
    ids = set()
    for fd in (proc / "fd").iterdir():
        try:
            match = re.fullmatch(r"rollout-.*-(" + UUID + r")\.jsonl", fd.readlink().name)
            if match:
                ids.add(match[1])
        except OSError:
            continue
    return ids.pop() if len(ids) == 1 else None


def session(conn, number):
    bus, name = conn
    return dbus.Interface(bus.get_object(name, f"/Sessions/{int(number)}"), confirm.SESSION)


def capture_window(conn, window):
    tabs = []
    current = int(window.currentSession(timeout=1))
    for number in window.sessionList(timeout=1):
        tab = session(conn, number)
        pid = int(tab.foregroundProcessId(timeout=1))
        proc = Path("/proc") / str(pid if pid > 0 else int(tab.processId(timeout=1)))
        try:
            cwd = os.readlink(proc / "cwd")
        except OSError:
            proc = Path("/proc") / str(int(tab.processId(timeout=1)))
            cwd = os.readlink(proc / "cwd")
        tabs.append(dict(cwd=cwd, active=int(number) == current,
                         title=str(tab.title(1, timeout=1)), thread=thread_id(proc)))
    return tabs


def count(profile, app):
    return sum(entry.get("app", "").removesuffix(".desktop") == app
               for entry in profile.get("windows", []))


def fingerprint(profile):
    return hashlib.sha256(json.dumps(profile.get("windows", []), sort_keys=True).encode()).hexdigest()


def save(profile, windows):
    browser_tabs.clear_links()
    terminals = []
    if count(profile, KONSOLE):
        pids = dict.fromkeys(w["pid"] for w in windows(KONSOLE) if w["panel"])
        for pid in pids:
            try:
                conn = confirm.connection(pid)
                if conn:
                    for window in interfaces(*conn):
                        tabs = capture_window(conn, window)
                        if tabs:
                            terminals.append(tabs)
            except ERRORS:
                continue
    browser = browser_tabs.snapshot(count(profile, BROWSER))
    STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=STATE.parent, mode="w", delete=False) as f:
        try:
            json.dump(dict(windows=fingerprint(profile),
                           browser=browser,
                           terminals=terminals[:count(profile, KONSOLE)]), f)
            f.flush()
            os.replace(f.name, STATE)
        finally:
            Path(f.name).unlink(missing_ok=True)
    return len(terminals) == count(profile, KONSOLE) and len(browser) == count(profile, BROWSER)


def directory(tab):
    path = Path(tab["cwd"])
    return str(path if path.is_absolute() and path.is_dir() else Path.home())


def populate(conn, window, tabs):
    first = int(window.currentSession(timeout=1))
    profile = window.defaultProfile(timeout=1)
    active = first
    for index, tab in enumerate(tabs):
        number = first if not index else window.newSession(profile, directory(tab), timeout=2)
        if tab.get("title"):
            session(conn, number).setTitle(1, tab["title"], timeout=1)
        if tab["active"]:
            active = number
    window.setCurrentSession(active, timeout=1)


def launch(args, app, windows, before, deadline):
    sp.run(args, check=True, timeout=3, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    while time.monotonic() < deadline:
        time.sleep(.15)
        for w in windows(app):
            if w["id"] not in before:
                return w
    raise TimeoutError()


def restore(profile, windows, launch_args, floating):
    try:
        data = json.loads(STATE.read_text())
        if not profile.get("windows") or data["windows"] != fingerprint(profile):
            return
        deadline = time.monotonic() + 4
        if count(profile, BROWSER) and not windows(BROWSER):
            try:
                before = set()
                for urls in data.get("browser") or [[]]:
                    paths = browser_tabs.links(urls) if urls else []
                    options = ["--new-window", *paths] if paths else ["--restore-last-session"]
                    w = launch(launch_args(BROWSER) + options, BROWSER, windows, before, deadline)
                    before.add(w["id"])
            except ERRORS:
                pass
            deadline = time.monotonic() + 4
        if not data["terminals"]:
            return
        existing = windows(KONSOLE)
        for saved in data["terminals"][len(existing):]:
            if time.monotonic() >= deadline:
                break
            # Only a fresh Konsole gets -e. Never type into an existing shell.
            tabs = sorted(saved, key=lambda t: not bool(t.get("thread")))
            args = [floating, "run", "/usr/bin/konsole", "--separate", "--workdir", directory(tabs[0])]
            thread = tabs[0].get("thread")
            codex = Path.home() / ".local/bin/codex"
            if (thread and re.fullmatch(UUID, thread) and os.access(codex, os.X_OK)
                    and Path(tabs[0]["cwd"]).is_dir()):
                args.extend(["-e", str(codex), "resume", thread])
            w = launch(args, KONSOLE, windows, {e["id"] for e in existing}, deadline)
            existing.append(w)
            conn = confirm.connection(w["pid"])
            if conn:
                populate(conn, next(interfaces(*conn)), tabs)
    except ERRORS + (AttributeError, KeyError, TypeError, IndexError, StopIteration):
        # Frametop can still launch missing windows from the ordinary profile.
        return
