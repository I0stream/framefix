"""Hold idle inhibitors only for live Codex turns above the battery reserve."""
import os
from pathlib import Path
import re
import time
import sys
import subprocess

RESERVE = 15
# Match only top-level lifecycle records. Never decode, copy or log messages.
EVENT = re.compile(rb'(?m)^\{"timestamp":"[^"\n]{1,50}",("[a-z_]+":[0-9]+,)?"type":"event_msg","payload":\{"type":"(task_started|turn_started|task_complete|turn_complete|turn_aborted)"')


def charged(root=Path("/sys/class/power_supply")):
    try:
        levels = []
        for device in root.iterdir():
            if (device / "type").read_text().strip() != "Battery":
                continue
            scope = device / "scope"
            if scope.exists() and scope.read_text().strip() == "Device":
                continue
            levels.append(int((device / "capacity").read_text()))
        return bool(levels) and all(RESERVE < n <= 100 for n in levels)
    except (OSError, ValueError):
        return False


def active(path, previous=None):
    """Scan backwards on first observation, then only changed data."""
    with path.open("rb") as stream:
        info = os.fstat(stream.fileno())
        key = (info.st_dev, info.st_ino)
        end = info.st_size
        start, running = 0, False
        if previous and previous[0] == key and previous[1] <= end:
            _, start, running = previous
        cursor = end
        while cursor > start:
            offset = max(start, cursor - 65536)
            stream.seek(offset)
            block = stream.read(min(end - offset, cursor - offset + 192))
            last = None
            for match in EVENT.finditer(block):
                last = match[2]
            if last:
                running = last.endswith(b"_started")
                break
            cursor = offset
        return key, max(0, end - 192), running


def sessions(proc=Path("/proc"), home=Path.home()/".codex/sessions"):
    for process in proc.glob("[0-9]*"):
        try:
            if process.stat().st_uid != os.getuid() or (process/"comm").read_text().strip() != "codex":
                continue
            for fd in (process/"fd").iterdir():
                try:
                    path = fd.readlink()
                    if path.is_relative_to(home) and path.match("rollout-*.jsonl"):
                        yield path
                except OSError:
                    continue
        except OSError:
            continue


def working(cache):
    current = {}
    for path in set(sessions()):
        try:
            current[path] = active(path, cache.get(path))
        except OSError:
            continue
    cache.clear()
    cache.update(current)
    return any(state[2] for state in current.values())


class Guard:
    def __init__(self):
        self.locks = []
        self.desktop = None

    def update(self, wanted):
        if wanted == bool(self.locks):
            return
        if not wanted:
            for fd in self.locks:
                os.close(fd)
            self.locks.clear()
            if self.desktop:
                agent, cookie = self.desktop
                self.desktop = None
                agent.ReleaseInhibition(cookie, timeout=2)
            print("Normal power management", flush=True)
            return

        import dbus
        manager = dbus.Interface(dbus.SystemBus().get_object(
            "org.freedesktop.login1", "/org/freedesktop/login1"),
            "org.freedesktop.login1.Manager")
        self.locks.append(manager.Inhibit(
            "sleep", "Framefix", "Codex working", "block-weak", timeout=2).take())
        # PowerDevil InterruptSession only. Leave screen power management alone.
        try:
            address = desktop_file()
            bus = (dbus.bus.BusConnection(address.read_text())
                   if address.exists() else dbus.SessionBus())
            agent = dbus.Interface(bus.get_object(
                "org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement/PolicyAgent"),
                "org.kde.Solid.PowerManagement.PolicyAgent")
            self.desktop = agent, agent.AddInhibition(1, "Framefix", "Codex working", timeout=2)
        except dbus.DBusException:
            print("Desktop unavailable, using system sleep inhibitor only", flush=True)
        print("Codex active above reserve", flush=True)


def desktop_file():
    return Path("/run/user") / str(os.getuid()) / "framefix-codex-desktop"


def main():
    guard = Guard()
    cache = {}
    try:
        while True:
            guard.update(charged() and working(cache))
            time.sleep(1)
    finally:
        guard.update(False)


if __name__ == "__main__":
    if sys.argv[1:] == ["--desktop"]:
        os.umask(0o077)
        desktop_file().write_text(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        subprocess.run(["systemctl", "--user", "--no-block", "try-restart", "framefix-codex-awake.service"], check=True)
    else:
        main()
