#!/usr/bin/python3
"""Open the current COMMANDS.md tables directly in Qt, offline."""
import fcntl
import json
import socket
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import threading
from contextlib import contextmanager
import capture

HERE = Path(__file__).resolve().parent
TITLE = "Framefix Commands"
ENTRY = Path.home() / ".local/share/applications/framefix-commands.desktop"
VIEWER = ENTRY.with_name("framefix-sheet-viewer.desktop")
TRAY = Path.home() / ".local/lib/framefix/commands-tray"
AUTOSTART = Path.home() / ".config/frametop/autostart/framefix-commands.desktop"
MARK = "# Framefix command viewer\n"

def primary_wake():
    try:
        config = json.loads((Path.home() / ".config/frametop-voice.json").read_text())
        return (config.get("wake_phrases") or ["Xbox"])[0].title()
    except (OSError, ValueError, AttributeError, TypeError, KeyError):
        return "Xbox"


def save_wake(value):
    import framevoice
    import feedback
    try:
        framevoice.configure(True, value)
    except (OSError, ValueError, TypeError, AttributeError):
        feedback.tell("Wake phrase could not be saved", "error")
        return
    try:
        reply = framevoice.output(str(framevoice.ROOT / "voice/ft-voice"), "reload")
        if not json.loads(reply).get("ok"):
            raise ValueError
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        feedback.tell("Saved · Reload Frametop Voice to apply", "error")
        return
    feedback.tell("Wake phrase saved · Voice reloaded")


def session_busy():
    # The session holds this lock from authorization through cleanup.
    lock = capture.RUNTIME / "frametop-hands/framefix.lock"
    try:
        with lock.open("rb") as handle:
            fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
        return False
    except FileNotFoundError:
        return False
    except OSError:
        return True

def start_cutouts():
    if not session_busy():
        # Keep sudo and tmux on a real terminal, independent of the command sheet.
        with subprocess.Popen(["konsole", "--separate", "-e", str(HERE / "occlusion/session"), "light"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
            proc.wait()

@contextmanager
def recording_monitor():
    # A private directory gives QML a file watcher without a server or writable API.
    with tempfile.TemporaryDirectory(prefix="framefix-sheet-") as folder:
        stop = threading.Event()
        def poll():
            previous = None
            while not stop.is_set():
                try:
                    state = capture.recording_state()
                except (OSError, subprocess.SubprocessError):
                    state = "unknown"
                current = Path(folder) / state
                if current != previous:
                    current.touch()
                    if previous:
                        previous.unlink(missing_ok=True)
                    previous = current
                marker = Path(folder) / "cutouts-busy"
                if session_busy():
                    if not marker.exists():
                        marker.touch()
                else:
                    marker.unlink(missing_ok=True)
                stop.wait(1)
        worker = threading.Thread(target=poll)
        worker.start()
        try:
            yield Path(folder).as_uri()
        finally:
            stop.set()
            worker.join()

def rows(text):
    section = ""
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("| ") and not line.startswith(("| Say", "| ---")):
            say, result = line.strip("| ").replace("**", "").replace("`", "").split("|", 1)
            yield [section, say.strip(), result.strip()]

def tray_entry(remove=False):
    if AUTOSTART.is_symlink() or (AUTOSTART.exists() and not AUTOSTART.read_text().startswith(MARK)):
        raise RuntimeError("Preserving unmanaged tray entry")
    if remove:
        AUTOSTART.unlink(missing_ok=True)
        return
    subprocess.run([HERE / "build-tray"], check=True)
    AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
    AUTOSTART.write_text(MARK + f"""[Desktop Entry]
Type=Application
Name=Framefix Voice Commands
Exec="{TRAY}" "{HERE}"
X-KDE-autostart-phase=2
NoDisplay=true
Terminal=false
""")

def viewer_entry(remove=False):
    # A separate desktop ID lets ft-float launch on a screen without recursively
    # invoking the normal open-or-focus launcher.
    write_entry(VIEWER, TITLE, "Desktop command viewer", HERE / "sheet.py",
                " --viewer", remove, hidden=True)

def launcher(remove=False):
    tray_entry(remove)
    viewer_entry(remove)
    write_entry(ENTRY, TITLE, "Search local voice commands", HERE / "sheet.py", "", remove)
    write_entry(ENTRY.with_name("framefix-reopen.desktop"), "Framefix Reopen Workspace",
                "Restore saved apps and panels", HERE / "panels.py", " reopen", remove)

def write_entry(entry, title, comment, script, args, remove, hidden=False):
    if entry.is_symlink() or (entry.exists() and not entry.read_text().startswith(MARK)):
        raise RuntimeError("Preserving unmanaged desktop entry")
    if remove:
        entry.unlink(missing_ok=True)
        return
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(MARK + f"""[Desktop Entry]
Type=Application
Name={title}
NoDisplay={"true" if hidden else "false"}
Comment={comment}
Exec=/usr/bin/python3 "{script}"{args}
Icon=help-contents
Categories=Utility;
Terminal=false
""")

if __name__ == "__main__":
    if sys.argv[1:] in (["install"], ["remove"]):
        launcher(sys.argv[1] == "remove")
    elif sys.argv[1:] != ["--viewer"] and os.environ.get("XDG_RUNTIME_DIR", "").endswith("/frametop"):
        os.execv(sys.executable, [sys.executable, str(HERE / "panels.py"), "open", "framefix-commands"])
    else:
        data = list(rows((HERE / "COMMANDS.md").read_text()))
        # Only accept the exact button event. Never execute a command from sheet text.
        menu = Path.home() / ".local/share/frametop/releases/current/steam/ft-steam"
        capture.SPLIT.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with recording_monitor() as status, subprocess.Popen(
                ["/usr/bin/qml6", str(HERE / "Sheet.qml"), "--", primary_wake(), capture.SPLIT.parent.as_uri(), status, json.dumps(data)],
                              stderr=subprocess.PIPE, text=True,
                              env=dict(os.environ, QT_FORCE_STDERR_LOGGING="1", QT_LOGGING_RULES="qml.warning=true", QT_MESSAGE_PATTERN="%{message}")) as viewer:
            for line in viewer.stderr:
                event = line.strip()
                if event.startswith("framefix-wake "):
                    save_wake(event.removeprefix("framefix-wake "))
                    continue
                if event in {"double-click-on", "double-click-off", "stick-dictation-on", "stick-dictation-off",
                             "live-dictation-on", "live-dictation-off"}:
                    name, enabled = event.rsplit("-", 1)
                    flag = capture.SPLIT.parent / name
                    try:
                        if enabled == "on":
                            flag.touch(mode=0o600)
                        else:
                            flag.unlink(missing_ok=True)
                        if name == "live-dictation":
                            continue
                        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as client:
                            client.settimeout(0.5)
                            client.sendto(b"framefix-buttons", "\0frametop_relay")
                    except OSError as error:
                        print(error, file=sys.stderr)
                    continue
                if event in {"framefix-split-on", "framefix-split-off"}:
                    try:
                        if event == "framefix-split-on":
                            capture.SPLIT.touch(mode=0o600)
                        else:
                            capture.SPLIT.unlink(missing_ok=True)
                    except OSError as error:
                        print(error, file=sys.stderr)
                    continue
                if event in {"framefix-cast-start", "framefix-cast-stop"}:
                    # Pairing and browser lifetime must never block other sheet commands.
                    action = event.removeprefix("framefix-cast-")
                    threading.Thread(target=subprocess.run, daemon=True,
                                     args=([sys.executable, HERE / "cast/share.py", action],)).start()
                    continue
                if event == "framefix-occlusion-on":
                    threading.Thread(target=start_cutouts, daemon=True).start()
                    continue
                if event == "framefix-occlusion-off":
                    command = [sys.executable, HERE / "framevoice.py", "command", "occlusion off"]
                elif event == "framefix-open-steam":
                    command = [menu, "menu"]
                elif event in {"framefix-record-start", "framefix-record-stop"}:
                    command = [sys.executable, HERE / "capture.py", event.removeprefix("framefix-record-")]
                elif event in {"framefix-panel-save", "framefix-panel-hide", "framefix-panel-reopen", "framefix-panel-level", "framefix-panel-one", "framefix-panel-both",
                               "framefix-panel-hide-steam", "framefix-panel-show-steam"}:
                    command = [sys.executable, HERE / "panels.py", event.removeprefix("framefix-panel-")]
                else:
                    sys.stderr.write(line)
                    continue
                try:
                    subprocess.run(command, check=True, timeout=70)
                except (OSError, subprocess.SubprocessError) as error:
                    print(error, file=sys.stderr)
            sys.exit(viewer.wait())
