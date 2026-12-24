"""Run a focused scenario in Frametop's fake-device harness."""
import sys
from pathlib import Path
from relay import adapt

base = Path(sys.argv[1]) / "input"
path = base / "input-relay.py"
test = base / "test/keys-test.py"
data = path.read_bytes()
assert adapt(data) and adapt(data + b" ") is None
sys.argv = [str(test), str(path)]
harness = test.read_text().replace("src = f.read().replace", "src = adapt(f.read().encode()).replace")
start = harness.index("    key(META, 1); key(META, 0)")
end = harness.index('    print("FAILED:')
scenario = """
    typed()
    menus = len(lines(steam_log))
    for meta, shift in [(125, 42), (126, 54)]:
        typed()
        key(meta, 1); key(meta, 0)
        check("launcher", typed(), [f"key {meta} 1", f"key {meta} 0"])
        check("no Steam", len(lines(steam_log)), menus)
        for first, second in [(shift, meta), (meta, shift)]:
            key(first, 1); key(second, 1); key(second, 0); key(first, 0)
            menus += 1
            check("Steam once", len(lines(steam_log)), menus)
    LOG.clear()
    key(META, 1); key(SHIFT, 1); key(35, 1); key(35, 0); key(SHIFT, 0); key(META, 0)
    check("screens", [m for m in LOG if m.startswith("key combination")],
          ["key combination 42+125+35: screens_toggle"])
    check("no extra Steam", len(lines(steam_log)), menus)
"""
# Reuse the pinned harness's private helper socket and claim-pulse filter.
setup = harness.index("    helper = socket.socket(")
scenario += harness[setup:harness.index("    key(relay.BTN_LEFT", setup)]
scenario += """
    for button, name in [(relay.BTN_LEFT, "trigger"), (relay.BTN_RIGHT, "b")]:
        key(button, 1, ms_w)
        key(button, 0, ms_w)
        check(f"{name} press and release reach the pointer", clicks(),
              [f"btn {name} 1", f"btn {name} 0"])
    helper.close()
"""
exec(compile(harness[:start] + scenario + harness[end:], str(test), "exec"),
     {"__file__": str(test), "__name__": "__main__", "adapt": adapt})
