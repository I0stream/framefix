#!/usr/bin/python3
"""Open the current COMMANDS.md tables directly in Qt, offline."""
import json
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
MARK = "# Framefix command viewer\n"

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

def launcher(remove=False):
    write_entry(ENTRY, TITLE, "Search local voice commands", HERE / "sheet.py", "", remove)
    write_entry(ENTRY.with_name("framefix-reopen.desktop"), "Framefix Reopen Workspace",
                "Restore saved apps and panels", HERE / "panels.py", " reopen", remove)

def write_entry(entry, title, comment, script, args, remove):
    if entry.is_symlink() or (entry.exists() and not entry.read_text().startswith(MARK)):
        raise RuntimeError("Preserving unmanaged desktop entry")
    if remove:
        entry.unlink(missing_ok=True)
        return
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(MARK + f"""[Desktop Entry]
Type=Application
Name={title}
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
        with recording_monitor() as status, subprocess.Popen(
                ["/usr/bin/qml6", str(HERE / "Sheet.qml"), "--", status, json.dumps(data)],
                              stderr=subprocess.PIPE, text=True,
                              env=dict(os.environ, QT_FORCE_STDERR_LOGGING="1", QT_LOGGING_RULES="qml.warning=true", QT_MESSAGE_PATTERN="%{message}")) as viewer:
            for line in viewer.stderr:
                event = line.strip()
                if event == "framefix-occlusion-off":
                    command = [sys.executable, HERE / "framevoice.py", "command", "occlusion off"]
                elif event == "framefix-open-steam":
                    command = [menu, "menu"]
                elif event in {"framefix-record-start", "framefix-record-stop"}:
                    command = [sys.executable, HERE / "capture.py", event.removeprefix("framefix-record-")]
                elif event in {"framefix-panel-save", "framefix-panel-reopen", "framefix-panel-level", "framefix-panel-one", "framefix-panel-both",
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
