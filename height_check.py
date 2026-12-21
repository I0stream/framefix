#!/usr/bin/python3
"""Read-only comparison against the Framefix Resume Apps desktop heights."""
from contextlib import closing
import math
from pathlib import Path
import sys

from screen_height import head, heights


def compare(sock, saved):
    before = head(sock)[1]
    hidden = set(map(int, sock.ask("concealed").split()[1:]))
    present = {int(item.split(":")[0]) for item in sock.ask("screens").split()[2:]}
    rows = []
    for n, expected in sorted(saved.items()):
        if n not in present or n in hidden:
            continue
        state = sock.ask(f"get {n}").split()
        if state[16] == "none":
            rows.append((n, expected, float(state[2])))
    after = head(sock)[1]
    if not rows or abs(after-before) > .01 or not all(math.isfinite(y) for _, _, y in rows):
        return "INCONCLUSIVE", []
    output = []
    mismatch = False
    for n, expected, y in rows:
        live = y - (before+after)/2
        delta = live - expected
        mismatch |= abs(delta) > .010001
        output.append(f"Screen {n}  saved {expected*100:+.1f} cm  live {live*100:+.1f} cm  difference {delta*100:+.1f} cm")
    return ("DIFFERENCE" if mismatch else "MATCH"), output


def main():
    sys.path.insert(0, str(Path.home()/".local/share/frametop/releases/current/layout"))
    import ft_layout as ft
    try:
        with closing(ft.screens_socket()) as sock:
            status, lines = compare(sock, heights(ft.load_layout()))
    except (RuntimeError, OSError, ValueError, IndexError, TypeError):
        sys.exit("INCONCLUSIVE — check desktop, tracking, saved layout and socket access.")
    print(status, *lines, sep="\n")
    if status == "INCONCLUSIVE":
        sys.exit("Hold still with a visible, unpinned saved desktop and retry.")
    if status == "DIFFERENCE":
        print("A difference alone cannot identify the cause. Compare immediately after Reopen workspace.")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
