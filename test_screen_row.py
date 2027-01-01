import math
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import menu_layout
import screen_height
from unittest.mock import Mock
from layout_geometry import turn_yaw
from screen_row import arrange


class Row(unittest.TestCase):
    def setUp(self):
        self.ft = Mock(turn_yaw=turn_yaw)
        self.count = 3
        self.hidden = set()
        self.head = "ok 10 8 -4 90"
        self.poses = {}
        self.curves = {}

    def ask(self, cmd):
        verb, *args = cmd.split()
        if verb == "screens":
            return f"ok {self.count} " + " ".join(
                f"{i}:1920x1080:1.60" for i in range(1, self.count+1))
        if verb == "concealed":
            return "ok " + " ".join(map(str, self.hidden))
        if verb == "head":
            return self.head
        if verb == "show":
            return "ok"
        n = int(args[0])
        if verb == "get":
            return "ok " + "0 " * 14 + f"{self.curves.get(n, 0)} none"
        if verb == "curve":
            self.curves[n] = float(args[1])
            return "ok"
        if verb == "place":
            self.poses[n] = list(map(float, args[1:]))
        elif verb == "reveal":
            self.hidden.discard(n)
        elif verb == "conceal":
            self.hidden.add(n)
        else:
            self.fail(cmd)
        return "ok"

    def test_recovery(self):
        self.hidden = {1, 2}
        self.assertTrue(arrange(self.ft, self, 1, "reset"))
        self.assertEqual(self.hidden, {3})
        self.assertEqual(set(self.poses), {1, 2})
        for x, y, z, yaw, pitch, roll in self.poses.values():
            self.assertAlmostEqual(math.hypot(x-10, z+4), 1.524, places=4)
            self.assertEqual((y, pitch, roll), (8, 0, 0))
            self.assertLess(x, 10)
        self.assertGreater(self.poses[1][2], -4)
        self.assertLess(self.poses[2][2], -4)

    def test_curved_edges(self):
        self.curves = {1: 1.1, 2: 5.0}
        arrange(self.ft, self, 1, "reset")
        self.assertEqual(self.curves, {1: 1.524, 2: 1.524})
        separation = math.radians(self.poses[1][3] - self.poses[2][3])
        self.assertAlmostEqual(separation * 1.524 - 1.6, .08, places=4)

    def test_buttons(self):
        self.assertFalse(arrange(self.ft, self, 2, "2"))
        self.assertFalse(arrange(self.ft, self, 2, "add"))
        for n in ("1", "3"):
            self.assertTrue(arrange(self.ft, self, 2, n))
        self.assertEqual(self.hidden, {1, 3})
        self.assertEqual(self.poses[2][:3], [8.476, 8, -4])
        for _ in range(2):
            self.assertTrue(arrange(self.ft, self, 2, "add"))
        self.assertEqual(self.hidden, set())
        self.assertEqual(self.poses[2][:3], [8.476, 8, -4])
        self.assertFalse(arrange(self.ft, self, 2, "add"))

    def test_no_pose(self):
        self.head = "ok 1 nan 3 0"
        with self.assertRaises(RuntimeError):
            arrange(self.ft, self, 1, "reset")
        self.assertFalse(self.poses)

    def test_capacity(self):
        for self.count in (1, 2):
            self.assertTrue(arrange(self.ft, self, 1, "reset"))
            self.assertFalse(arrange(self.ft, self, 1, "add"))
        self.count = 4
        with self.assertRaises(RuntimeError):
            arrange(self.ft, self, 1, "reset")

    def test_menu_reset(self):
        self.count = 2
        bar = menu_layout.frame([1, .37,0,0,2, 0,.37,0,3, 0,0,.37,4])
        moved = menu_layout.frame([1, 0,0,.37,10, 0,.37,0,-16, -.37,0,0,-4])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "layout.json"
            with patch("menu_layout.current", return_value=bar):
                with patch.object(self, "ask", side_effect=self.capture):
                    arrange(self.ft, self, 1, "save", path)
            self.assertFalse(self.poses)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with patch("menu_layout.current", return_value=moved):
                arrange(self.ft, self, 1, "reset", path)
            for n, z in [(1,-3), (2,-5)]:
                x,y,actual_z,yaw,pitch,roll = self.poses[n]
                self.assertEqual((x,y,actual_z,roll), (8,7.8,z,0))
                self.assertAlmostEqual(yaw, math.degrees(math.atan2(2,-4-z)), places=3)
                self.assertAlmostEqual(pitch, math.degrees(math.atan2(-.2,math.sqrt(5))), places=3)
            with patch("menu_layout.current", side_effect=ValueError):
                arrange(self.ft, self, 1, "reset", path)
            self.assertEqual(self.poses[1][1], 7.8)

    def capture(self, cmd):
        if cmd.startswith("get "):
            x = 1 if cmd=="get 1" else 3
            return f"ok {x} 7.8 2 " + "0 " * 12 + "none"
        return Row.ask(self, cmd)

    def test_workspace_heights(self):
        layout = {"layouts": {screen_height.WORKSPACE: [
            {"pos": [0, -.2, -1]}, {"pos": [1, .25, -1]}]}}
        self.count = 2
        arrange(self.ft, self, 1, "reset", layout=layout)
        self.assertEqual([self.poses[i][1] for i in (1, 2)], [7.8, 8.25])
        arrange(self.ft, self, 1, "standard", layout=layout)
        self.assertEqual([self.poses[i][1] for i in (1, 2)], [8, 8])

    def test_save_and_reopen_height(self):
        sock = self.ft.screens_socket.return_value
        self.ft.backend.return_value = "screens"
        self.ft.streams_only.return_value = False
        sock.ask.side_effect = [self.head, "ok 1 -5 3 45", "ok"]
        screen_height.save_reference(self.ft)
        sock.ask.assert_called_with("arrangedfrom 1.0000 8.0000 3.0000 45.00")
        layout = {"layouts": {screen_height.WORKSPACE: [
            {"pos": [0, -.2, -1]}, {"pos": [1, .25, -1]}]}}
        state = "ok 2 -5 3 0 0 -1 0 1 0 1 0 0 1 2 0 none"
        sock.ask.reset_mock()
        sock.ask.side_effect = ["ok 2 1:1x1:1 2:1x1:1", "ok 0 2 0 0", state,
                                "ok", state.replace("-5", "1.8"), state.replace("none", "head")]
        screen_height.verify_reopen(self.ft, layout)
        commands = [c.args[0] for c in sock.ask.call_args_list]
        self.assertEqual([s for s in commands if s.startswith("pose ")],
                         ["pose 1 0 0 1 2 0 1 0 1.80000 -1 0 0 3"])


class ScreenStartup(unittest.TestCase):
    def test_last_menu_choice_survives_startup(self):
        import os
        import ft_layout as ft
        import panels

        with tempfile.TemporaryDirectory() as directory, patch.object(
                ft, "LAYOUT_PATH", str(Path(directory) / "layout.json")), patch.dict(
                os.environ, FT_PROFILE=""):
            for default in ("Work", None):
                ft.save_layout(dict(default_profile=default, screens=[{}, {}],
                                    layouts={"Work": [{}, {}]},
                                    profiles={"Work": {"hidden": [1], "windows": []},
                                              "Focus": {"hidden": [2]}}))
                for action in ("one", "both"):
                    panels.panel_action(Mock(), action, ft)
                    layout = ft.load_layout()
                    name = ft.start_profile(layout)
                    if name:
                        ft.use_hidden(layout, name)
                    self.assertFalse(layout["screens"][0].get("hidden"))
                    self.assertEqual(bool(layout["screens"][1].get("hidden")), action == "one")
                    self.assertEqual(layout["profiles"]["Focus"], {"hidden": [2]})


class SecondDesktop(unittest.TestCase):
    def test_both_places_second_right_of_first_even_after_turning(self):
        import panels
        for pin in ("none", "head"):
            commands = []
            def ask(cmd):
                commands.append(cmd)
                return {"head": "ok 10 1 4 -90",
                        "get 1": "ok 8 1.5 4 0 0 -1 0 1 0 1 0 0 1.6 .9 2 none",
                        "get 2": f"ok 7 1 4 0 0 -1 0 1 0 1 0 0 1.6 .9 3 {pin}"}.get(cmd, "ok")
            panels.select_screens(Mock(ask=ask), "both", Mock(screen_count=lambda _: 1))
            moves = [cmd for cmd in commands if cmd.startswith("place 2 ")]
            if pin == "head":
                self.assertFalse(moves)
                continue
            self.assertEqual(len(moves), 1)
            x, y, z, yaw, *_ = map(float, moves[0].split()[2:])
            self.assertAlmostEqual(y, 1.5)
            self.assertLess(z, 4)
            self.assertAlmostEqual(math.hypot(x-10, z-4), 2, places=4)
            self.assertLess(yaw, 45)
            self.assertLess(commands.index(moves[0]), commands.index("reveal 2"))
