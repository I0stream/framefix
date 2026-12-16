"""Lower active music streams during Frametop voice requests. Never save event text."""
import asyncio
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time

RUNTIME = Path("/run/user") / str(os.getuid())
SOCKET = RUNTIME / "frametop-voice/control.sock"
STATE = RUNTIME / "framefix-duck.json"
APPS = {"chromium", "google chrome", "spotify", "spotify premium"}
LIMIT = 24

def streams():
    raw = sp.check_output(["pactl", "-f", "json", "list", "sink-inputs"], timeout=2)
    result = {}
    for stream in json.loads(raw):
        props = stream["properties"]
        app = props.get("application.name", "").casefold()
        serial = props.get("object.serial")
        if app not in APPS or not serial:
            continue
        key = f"{app}:{serial}:{stream['index']}"
        result[key] = (stream["index"], [c["value"] for c in stream["volume"].values()],
                       not stream["corked"] and not stream["mute"])
    return result

def volume(index, levels):
    sp.run(["pactl", "set-sink-input-volume", str(index), *map(str, levels)],
           timeout=2, check=True)

def lower():
    if STATE.exists():
        return
    pending = {}
    for key, (index, levels, playing) in streams().items():
        if not playing or not any(levels):
            continue
        reduced = [round(value * 0.45) for value in levels]
        pending[key] = [levels, reduced]
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(pending))
        tmp.replace(STATE)
        volume(index, reduced)

def restore():
    if not STATE.exists():
        return
    current = streams()
    for key, (original, reduced) in json.loads(STATE.read_text()).items():
        if key not in current:
            continue
        index, levels, _ = current[key]
        # Preserve any manual volume adjustment made during the command.
        if len(levels) == len(reduced) and all(abs(a-b) <= 2 for a,b in zip(levels, reduced)):
            volume(index, original)
    STATE.unlink(missing_ok=True)

async def listen(reader):
    deadline = None
    try:
        while True:
            try:
                remaining = None if deadline is None else max(0, deadline - time.monotonic())
                line = await asyncio.wait_for(reader.readline(), remaining)
            except TimeoutError:
                restore()
                deadline = None
                continue
            if not line:
                break
            event = json.loads(line).get("event")
            if event == "wake":
                deadline = time.monotonic() + LIMIT
                lower()
            elif event in ("command", "command_timeout", "error", "dictation_start"):
                restore()
                deadline = None
    finally:
        restore()

async def main():
    while True:
        restore()
        try:
            reader, writer = await asyncio.open_unix_connection(SOCKET)
        except (FileNotFoundError, ConnectionRefusedError):
            await asyncio.sleep(2)
            continue
        try:
            writer.write(b"events\n")
            await writer.drain()
            await listen(reader)
        finally:
            writer.close()
        await asyncio.sleep(1)

if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["restore"]:
        restore()
    else:
        asyncio.run(main())
