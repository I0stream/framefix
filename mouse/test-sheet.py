"""Exercise the actual QML button with a fake Steam menu command."""
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as d:
    home = Path(d)
    tool = home / ".local/share/frametop/releases/current/steam/ft-steam"
    tool.parent.mkdir(parents=True)
    tool.write_text('#!/bin/sh\necho "$1" >> "$HOME/calls"\n')
    tool.chmod(0o700)
    qml = (root / "Sheet.qml").read_text().replace('text: "Open Steam"', '''
                text: "Open Steam"
                Component.onCompleted: clicked()
                Timer { running: true; interval: 500; onTriggered: Qt.quit() }''')
    (home / "Sheet.qml").write_text(qml)
    for name in ("sheet.py", "COMMANDS.md"):
        (home / name).write_bytes((root / name).read_bytes())
    subprocess.run(["python3", home / "sheet.py", "--viewer"], check=True, timeout=6,
                   env=dict(os.environ, HOME=d, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software"))
    assert (home / "calls").read_text() == "menu\n"
