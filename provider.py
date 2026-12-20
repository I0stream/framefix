"""Optional local provider status. Never starts a service or requests sensor access."""
import os
from pathlib import Path
import socket
import stat
import struct


def provider_status():
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if not runtime or not os.path.isabs(runtime):
        return "offline"
    path = Path(runtime) / "framefix-provider.sock"
    uid = os.getuid()
    try:
        for entry, kind in ((path.parent, stat.S_ISDIR), (path, stat.S_ISSOCK)):
            info = entry.lstat()
            if info.st_uid != uid or info.st_mode & 0o077 or not kind(info.st_mode):
                return "offline"
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
            client.settimeout(0.1)
            client.connect(str(path))
            credentials = struct.Struct("iII")
            peer = client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, credentials.size)
            if credentials.unpack(peer)[1] != uid:
                return "offline"
            client.sendall(b"STATUS/1")
            # One extra byte prevents oversized packets matching a valid prefix.
            return {b"IDLE/1": "idle", b"READY/1": "ready"}.get(client.recv(8), "offline")
    except (OSError, ValueError):
        return "offline"


if __name__ == "__main__":
    print(provider_status())
