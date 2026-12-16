#!/usr/bin/python3
"""Open the current COMMANDS.md tables directly in Qt, offline."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TITLE = "Framefix Commands"
ENTRY = Path.home() / ".local/share/applications/framefix-commands.desktop"
MARK = "# Framefix command viewer\n"

def rows(text):
    section = ""
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("| ") and not line.startswith(("| Say", "| ---")):
            say, result = line.strip("| ").replace("**", "").replace("`", "").split("|", 1)
            yield [section, say.strip(), result.strip()]

def launcher(remove=False):
    if ENTRY.is_symlink() or (ENTRY.exists() and not ENTRY.read_text().startswith(MARK)):
        raise RuntimeError("Preserving unmanaged desktop entry")
    if remove:
        ENTRY.unlink(missing_ok=True)
        return
    ENTRY.parent.mkdir(parents=True, exist_ok=True)
    ENTRY.write_text(MARK + f"""[Desktop Entry]
Type=Application
Name={TITLE}
Comment=Search local voice commands
Exec=/usr/bin/python3 "{HERE / 'sheet.py'}"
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
        os.execv("/usr/bin/qml6", ["qml6", str(HERE / "Sheet.qml"), "--", json.dumps(data)])
