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
from controller import DesktopButtons
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import Mock

with TemporaryDirectory() as folder:
    prefs = Path(folder)
    actions = []
    pointer = SimpleNamespace(driver_down=set())

    def click(name, value, now, source):
        assert name == "left" and source == "right"
        actions.append(value)
        (pointer.driver_down.add if value else pointer.driver_down.remove)("trigger")

    pointer.action = click
    fake = SimpleNamespace(lease=SimpleNamespace(current=pointer), pause=SimpleNamespace(paused=False),
                           vr_capture_until=0, desktop_until=10, rules={"controller_buttons": {}},
                           pc_typing=lambda now: False, do_action=Mock())
    buttons = DesktopButtons()
    buttons.bind(fake, 0, prefs)
    assert not buttons.buttons
    for option in ("double-click", "stick-dictation"):
        (prefs / option).touch()
    buttons.bind(fake, 0, prefs)
    for state in (1, 1, 0):
        assert buttons.event(fake, buttons.trigger, state, 1)
    for now in (1.05, 1.11, 1.17):
        buttons.tick_buttons(fake, now)
    assert actions == [1, 0, 1, 0]
    for state in (1, 1, 0):
        buttons.event(fake, buttons.stick, state, 2)
    fake.do_action.assert_called_once_with("dictate", 1, 2, "right")
    buttons.event(fake, buttons.bumper, 1, 3)
    buttons.tick_buttons(fake, 4)
    assert actions[-1] == 1
    buttons.event(fake, buttons.bumper, 0, 5)
    assert actions[4:] == [1, 0]
    buttons.event(fake, buttons.trigger, 1, 6)
    fake.pause.paused = True
    buttons.bind(fake, 6, prefs)
    assert actions[6:] == [1, 0] and not buttons.buttons
    fake.pause.paused = False
    fake.rules["controller_buttons"]["right/trigger"] = "left"
    buttons.bind(fake, 7, prefs)
    assert buttons.buttons == {buttons.stick}
    fake.rules["controller_in_games"] = True
    buttons.bind(fake, 8, prefs)
    assert not buttons.buttons
    print("Desktop trigger, drag, voice and binding guards passed")

exec(compile(harness[:start] + scenario + harness[end:], str(test), "exec"),
     {"__file__": str(test), "__name__": "__main__", "adapt": adapt})
