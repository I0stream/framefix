"""Desktop controller actions, embedded into the pinned relay by relay.py."""
from pathlib import Path as ControllerPath


class DesktopButtons:
    trigger = "right/trigger"
    bumper = "right/bumper"
    stick = "right/thumbstick"

    def __init__(self):
        self.buttons = set()
        self.held = set()
        self.owner = None
        self.steps = []
        self.due = 0

    def bind(self, relay, now, folder=None):
        folder = folder or ControllerPath.home() / ".config/framefix"
        rules = relay.rules
        selected = set()
        if not rules.get("controller_in_games") and not relay.pause.paused and now >= relay.vr_capture_until:
            taken = rules["controller_buttons"]
            if (relay.lease.current and folder.joinpath("double-click").is_file()
                    and not {self.trigger, self.bumper}.intersection(taken)):
                selected.update((self.trigger, self.bumper))
            if folder.joinpath("stick-dictation").is_file() and self.stick not in taken:
                selected.add(self.stick)
        if self.buttons != selected:
            self.cancel(now)
            self.held.clear()
        self.buttons = selected

    def cancel(self, now):
        if self.owner and (not self.steps or not self.steps[0]) and "trigger" in self.owner.driver_down:
            self.owner.action("left", 0, now, "right")
        self.owner = None
        self.steps.clear()

    def event(self, relay, button, value, now):
        if button not in self.buttons:
            return False
        if not value:
            self.held.discard(button)
            if button == self.bumper and not self.steps:
                self.cancel(now)
            return True
        if button in self.held:
            return True
        self.held.add(button)
        if now >= relay.desktop_until or relay.pause.paused or relay.pc_typing(now):
            return True
        if button == self.stick:
            relay.do_action("dictate", 1, now, "right")
            return True
        pointer = relay.lease.current
        if pointer and not self.owner and not pointer.driver_down:
            self.owner = pointer
            pointer.action("left", 1, now, "right")
            if button == self.trigger:
                self.steps = [0, 1, 0]
                self.due = now + .045
        return True

    def tick_buttons(self, relay, now):
        if not self.owner:
            return
        if (relay.lease.current is not self.owner or now >= relay.desktop_until
                or relay.pause.paused or relay.pc_typing(now)):
            self.cancel(now)
        elif self.steps and now >= self.due:
            if now - self.due > .15 or (self.steps[0] and self.owner.driver_down):
                if self.steps[0]:
                    self.owner = None
                self.cancel(now)
                return
            self.owner.action("left", self.steps.pop(0), now, "right")
            self.due = now + .055
            if not self.steps:
                self.owner = None

    def wait_buttons(self, now, default):
        return min(default, max(0, self.due - now)) if self.steps else default
