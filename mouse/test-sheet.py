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
                Timer { running: true; interval: 3800; onTriggered: Qt.quit() }''')
    qml = qml.replace("text: modelData[0]", "text: modelData[0]\n                    Component.onCompleted: clicked()", 1)
    (home / "panels.py").write_text('import sys, pathlib\nwith (pathlib.Path.home() / "calls").open("a") as f: print(sys.argv[1], file=f)\n')
    qml = qml.replace("required property string fileName",
                      'required property string fileName\n                    Timer { running: true; repeat: true; interval: 100; onTriggered: console.warn("test-state-" + parent.fileName) }')
    (home / "framevoice.py").write_text('import pathlib,sys\nassert sys.argv[1:] == ["command","occlusion off"]\nwith (pathlib.Path.home() / "calls").open("a") as f: print("off",file=f)\n')
    (home / "frametop-hands").mkdir()
    (home / "konsole").write_text('#!/bin/sh\nset -eu\ntest "$1" = --separate && test "$2" = -e && test "$3" = "$HOME/occlusion/session" && test "$4" = light || exit 1\necho on >> "$HOME/calls"\nflock "$HOME/frametop-hands/framefix.lock" sleep 1.6\n')
    (home / "konsole").chmod(0o700)
    qml = qml.replace('text: cutouts.count ?', 'onTextChanged: if (text === "Session busy") console.warn("busy-seen")\n                text: cutouts.count ?')
    qml = qml.replace('text: cutouts.count ?', 'Component.onCompleted: clicked()\n                text: cutouts.count ?')
    for label in ("Start recording", "Stop recording", "Occlusion off"):
        qml = qml.replace(f'text: "{label}"', f'text: "{label}"\n                Component.onCompleted: clicked()')
    (home / "capture.py").write_text('import pathlib\nstates = iter(["idle", "running"])\ndef recording_state(): return next(states, "idle") if (pathlib.Path.home() / "calls").exists() else "idle"\nif __name__ == "__main__": import panels\n')
    qml = qml.replace("id: splitMic", """id: splitMic
            Timer {
                running: true; interval: 150; repeat: true
                property int step: 0
                onTriggered: {
                    if (!splitMic.enabled) return
                    if (step === 0 && !splitMic.checked) { step++; splitMic.nextCheckState() }
                    else if (step === 1 && splitMic.checked) { step++; splitMic.nextCheckState() }
                    else if (step === 2 && !splitMic.checked) { stop(); console.warn("split-roundtrip") }
                }
            }""")
    with (home / "capture.py").open("a") as f:
        print("RUNTIME = pathlib.Path.home()", file=f)
        print('SPLIT = pathlib.Path.home() / "settings/separate-frame-mic"', file=f)
    (home / "Sheet.qml").write_text(qml)
    for name in ("sheet.py", "COMMANDS.md"):
        (home / name).write_bytes((root / name).read_bytes())
    result = subprocess.run(["python3", home / "sheet.py", "--viewer"], check=True, timeout=8, stderr=subprocess.PIPE, text=True,
                   env=dict(os.environ, HOME=d, PATH=d + ":" + os.environ["PATH"], QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software"))
    assert "busy-seen" in result.stderr, result.stderr
    assert "split-roundtrip" in result.stderr, result.stderr
    states = [line.strip() for line in result.stderr.splitlines() if line.startswith("test-state-")]
    states = [v for i,v in enumerate(states) if not i or v != states[i-1]]
    assert states == ["test-state-idle", "test-state-running", "test-state-idle"], result.stderr
    assert sorted((home / "calls").read_text().splitlines()) == [
        "both", "hide", "hide-steam", "level", "menu", "off", "on", "one", "reopen", "save", "show-steam", "start", "stop"]
