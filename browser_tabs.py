"""Read only the selected web addresses from Chromium's local session journal."""
from collections import defaultdict
import html
from pathlib import Path
import struct
import tempfile
from urllib.parse import urlsplit

PROFILE = Path.home() / ".var/app/org.chromium.Chromium/config/framefix-frametop"


def clear_links():
    folder = PROFILE / "framefix-reopen"
    if folder.is_symlink():
        return
    for path in folder.glob("tab-*.html"):
        try:
            path.unlink()
        except OSError:
            pass


def web(url):
    try:
        parsed = urlsplit(url)
        return (url.startswith(("http://", "https://")) and parsed.hostname
                and parsed.username is None and "\\" not in url
                and all(ord(c) > 32 for c in url))
    except ValueError:
        return False


def read_windows(stream):
    # Chromium components/sessions/core/session_service_commands.cc
    if stream.read(8) != b"SNSS\x03\x00\x00\x00":
        return []
    owners, positions, selected, focus = {}, {}, {}, {}
    history = defaultdict(dict)
    while header := stream.read(2):
        if stream.tell() > 32 * 1024 * 1024:
            return []
        size, = struct.unpack("<H", header)
        record = stream.read(size)
        if not size or len(record) != size:
            return []
        command, payload = record[0], record[1:]
        if command == 6:  # Pickle header, tab ID, navigation index, virtual URL
            tab, index, length = struct.unpack_from("<iii", payload, 4)
            if not 0 <= length <= len(payload) - 16:
                return []
            history[tab][index] = payload[16:16 + length].decode()
        elif command == 16:
            owners.pop(struct.unpack_from("<i", payload)[0], None)
        elif command == 17:
            closed, = struct.unpack_from("<i", payload)
            owners = {t: w for t, w in owners.items() if w != closed}
        elif command in (0, 2, 7, 8):
            a, b = struct.unpack("<ii", payload)
            if command == 0:
                owners[b] = a
            else:
                {2: positions, 7: selected, 8: focus}[command][a] = b
        elif command in (5, 11, 24):
            tab, start = struct.unpack_from("<ii", payload)
            if command == 11:
                start, count = 0, start
            elif command == 24:
                count, = struct.unpack_from("<i", payload, 8)
            else:
                count = 2**31
            history[tab] = {(i if i < start else i - count): url
                            for i, url in history[tab].items() if i < start or i >= start + count}
    groups = defaultdict(list)
    for tab, win in owners.items():
        url = history[tab].get(selected.get(tab))
        if url and web(url):
            position = positions.get(tab, 0)
            groups[win].append((position != focus.get(win, 0), position, url))
    return [[url for _, _, url in sorted(group)] for group in groups.values()]


def snapshot(expected):
    if not expected or not (PROFILE / "SingletonLock").is_symlink():
        return []
    try:
        latest = max((PROFILE / "Default/Sessions").glob("Session_*"))
        if latest.stat().st_size > 32 * 1024 * 1024:
            return []
        with latest.open("rb") as stream:
            groups = read_windows(stream)
        return groups if len(groups) == expected else []
    except (ValueError, OSError, struct.error):
        return []


def links(urls):
    # Keep sensitive URLs out of process arguments and Frametop launch logs.
    folder = PROFILE / "framefix-reopen"
    if folder.is_symlink():
        raise ValueError("Invalid tab directory")
    folder.mkdir(mode=0o700, exist_ok=True)
    paths = []
    for url in urls:
        if web(url):
            with tempfile.NamedTemporaryFile(mode="w", dir=folder, prefix="tab-", suffix=".html", delete=False) as f:
                f.write('<meta charset="utf-8"><meta name="referrer" content="no-referrer">'
                        '<meta http-equiv="refresh" content="0;url=' + html.escape(url) + '">')
                paths.append(Path(f.name).as_uri())
    return paths
