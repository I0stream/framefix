"""Adapt the pinned Frametop relay in memory, preserving its import paths."""
import hashlib
import runpy
import sys
from pathlib import Path

PIN = "665acbb83f973bf6707a5fda9304dcbca4599d6e486d5353289584ed51bf0858"


def adapt(data):
    if hashlib.sha256(data).hexdigest() != PIN:
        return None
    # Reuse the tap state so clicks, scrolling, drags and third keys cancel
    # the chord just as they cancel an ordinary modifier tap.
    source = data.decode().replace("class Relay:", Path(__file__).with_name("controller.py").read_text() + "\nclass Relay:")
    source = source.replace("        self.control = control  #", "        self.desktop_buttons = DesktopButtons()\n        self.control = control  #")
    source = source.replace("        if now < self.vr_capture_until:", """        self.desktop_buttons.bind(self, now)
        if now < self.vr_capture_until:""").replace(
        '            if self.rules.get("controller_in_games"):', """            if self.desktop_buttons.buttons:
                buttons = " ".join(sorted(set(buttons.split()) - {"-"} | self.desktop_buttons.buttons))
            if self.rules.get("controller_in_games"):""").replace(
        '        action = self.rules["controller_buttons"].get(button)', """        if self.desktop_buttons.event(self, button, value, now):
            return
        action = self.rules["controller_buttons"].get(button)""").replace(
        '        if cmd == "vrbtn" and', """        if cmd == "framefix-buttons" and uid == os.getuid():
            self.vr_bind(now)
            return
        if cmd == "vrbtn" and uid == os.getuid() and""").replace(
        '        self.volume.tick(now)', '        self.desktop_buttons.tick_buttons(self, now)\n        self.volume.tick(now)').replace(
        'min(self.volume.timeout(now,', 'min(self.desktop_buttons.wait_buttons(now, 1.0), self.volume.timeout(now,')
    return source.replace(
        "                self.held.tap = mod if",
        """                steam_chord = (
                    {self.held.tap, mod} == {42, KEY_LEFTMETA}
                    and self.held.modifiers == {self.held.tap}
                    and self.held.talk_code is None and not self.pc_typing(now)
                    and self.tap_action(KEY_LEFTMETA, code if mod == KEY_LEFTMETA else self.held.tap_code)[1] == "steam_menu")
                self.held.tap = mod if""").replace(
        "                self.held.tap_code = code",
        """                if steam_chord:
                    self.held.tap = "shift_meta"
                self.held.tap_code = code""").replace(
        "            if value == 0 and self.held.tap == mod:",
        """            if value == 0 and self.held.tap == "shift_meta":
                self.held.tap = None
                self.do_action("steam_menu", 1, now, "keyboard")
                self.do_action("steam_menu", 0, now, "keyboard")
            if value == 0 and self.held.tap == mod:""").replace(
        "        combo, action = self.tap_action(mod, code)",
        """        combo, action = self.tap_action(mod, code)
        if mod == KEY_LEFTMETA and action == "steam_menu":
            action = None""")


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    sys.argv = [str(path)]
    sys.path[0] = str(path.parent)
    source = adapt(path.read_bytes())
    if source is None:
        runpy.run_path(str(path), run_name="__main__")
    else:
        exec(compile(source, str(path), "exec"), {"__name__": "__main__", "__file__": str(path)})
