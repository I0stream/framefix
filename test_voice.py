import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import framevoice as v
import panels
import playback
import voice_commands

class TestVoice(unittest.TestCase):
    def test_upstream(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"test"):
            old = {"language":"en", "wake_word":False, "wake_phrases":["OLD"], "sounds":False, "commands":[{"say":["other"],"run":["true"]}]}
            v.CONFIG.write_text(json.dumps(old))
            v.configure(True)
            v.configure(True)
            commands, errors = voice_commands.parse(json.loads(v.CONFIG.read_text())["commands"])
            self.assertFalse(errors)
            self.assertEqual(len(commands), len(v.FIXED) + len(v.MEDIA) + len(v.phrases.LEADS) + 15)
            hit = voice_commands.match("Frame, open browser.", commands)
            self.assertEqual(v.route(hit.argv[-1]), [v.sys.executable, v.PANELS, "open", "org.chromium.Chromium"])
            v.configure(False)
            self.assertEqual(json.loads(v.CONFIG.read_text()), old)

    def test_reject(self):
        for text in ("open browser; reboot", "close everything", "volume up twice"):
            with self.assertRaises(ValueError):
                v.route(text)

    def test_close(self):
        win = {"id":"abcd", "app":"md.obsidian.Obsidian"}
        with patch.object(v,"output",return_value="ok "+json.dumps([win])):
            self.assertEqual(v.route("close obsidian"), [v.FLOAT,"close","abcd"])
        with patch.object(v,"output",return_value="ok "+json.dumps([win,win])):
            with self.assertRaises(ValueError):
                v.route("close obsidian")

    def test_media(self):
        active = ("org.mpris.mediaplayer2.chromium.instance2", "Playing", ["Pause"])
        paused = ("org.mpris.mediaplayer2.test", "Paused", ["Play"])
        with patch.object(playback, "sessions", return_value=[active, paused]):
            for phrase in ("pause Spotify", "pause", "pause music", "pause media"):
                self.assertEqual(v.route(phrase), ["Pause"])
            self.assertEqual(v.route("resume music"), ["Play"])
        with patch.object(playback, "sessions", return_value=[active, active]):
            with self.assertRaises(ValueError):
                v.route("pause spotify")

    def test_existing_browser(self):
        from unittest.mock import Mock
        sock = Mock()
        sock.ask.side_effect = lambda cmd: "ok 3 tile 0" if cmd == "tiles" else "ok always 1 60"
        win = dict(id="one", panel=3, activeAt=1, floating=True)
        layout = {"screens":[{},{}]}
        with patch.object(panels,"windows",return_value=[win, dict(win,id="two",activeAt=2)]), patch.object(panels.sp,"run") as run:
            panels.open_app(sock, "org.chromium.Chromium", layout)
            run.assert_called_once_with([v.FLOAT, "activate", "two"], check=True, timeout=6)
            self.assertEqual([call.args[0] for call in sock.ask.call_args_list],
                             ["state","conceal 1","conceal 2","tiles","stay 3 on","show"])

    def test_player_discovery(self):
        with patch.object(playback,"buses",return_value=["unix:path=/bus"]), patch.object(playback,"query",side_effect=[
            "org.mpris.MediaPlayer2.chromium.instance2", '{"data":true}', '{"data":"Playing"}']):
            self.assertEqual(v.route("pause spotify")[-1], "Pause")

    def test_workspace(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "HOME", Path(d)):
            (v.HOME/".config").mkdir()
            (v.HOME/".config/frametop-layout.json").write_text('{"layouts":{"Work":[]}}')
            self.assertEqual(v.route("workspace work"),[v.LAYOUT,"use","Work"])

    def test_assistant(self):
        self.assertEqual(v.route("Codex Review this.")[-2:], ["ask", "Review this."])
        self.assertEqual(v.route("cancel codex")[-2:], ["stop","framefix-codex.service"])

    def test_resume(self):
        import assistant as a
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            fake = base / "codex"
            fake.write_text("""#!/usr/bin/python3
import sys, pathlib, json
assert sys.argv[1:4] == ['exec','--sandbox','read-only']
text = sys.stdin.read()
if text.startswith('again'):
    assert sys.argv[4:6] == ['resume', 'test-id']
pathlib.Path(sys.argv[sys.argv.index('-o')+1]).write_text('summary')
print(json.dumps(dict(type='thread.started', thread_id='test-id')))
""")
            fake.chmod(0o700)
            with patch.object(a,"STATE",base), patch.object(a,"CODEX",fake), patch.object(a,"projects",return_value={"work":d}):
                self.assertEqual(a.task("work","first"),"summary")
                self.assertEqual(a.task("work","again"),"summary")
                self.assertIn("again",(a.folder("work")[1]/"transcript").read_text())

    def test_wake(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"voice"):
            v.configure(True)
            data = json.loads(v.CONFIG.read_text())
            self.assertTrue(data["wake_word"] and data["sounds"])
            self.assertEqual(data["wake_phrases"], ["FRAME"])
            self.assertEqual(data["advanced"]["wake"]["boost"], 1.575)
            commands, errors = voice_commands.parse(data["commands"])
            self.assertFalse(errors)
            for phrase in ("Pause Spotify.", "Play Spotify", "Resume music"):
                hit = voice_commands.match(phrase, commands)
                self.assertEqual(hit.argv[2:], [phrase.lower().rstrip(".")])
            for phrase in ("Open browser.", "Hide screens", "Show screens", "Hide second screen", "Codex check Git"):
                hit = voice_commands.match(phrase, commands)
                self.assertIsNotNone(hit)
                self.assertEqual(v.route(" ".join(hit.argv[2:])), v.route(phrase.rstrip(".")))

    def test_capture_speech(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"voice"):
            v.configure(True)
            commands, errors = voice_commands.parse(json.loads(v.CONFIG.read_text())["commands"])
            self.assertFalse(errors)
            for request, action in [
                ("Frame can you uhh do the thing, like uh make a screenshot", "screenshot"),
                ("Can you take a screen shot for me?", "screenshot"),
                ("Grab a quick screenshot please.", "screenshot"),
                ("Start a recording", "start"), ("Record my screen", "start"),
                ("Please stop the screen recording", "stop"), ("Finish recording", "stop")]:
                text, _ = voice_commands.strip_wake(request, ["FRAME"])
                hit = voice_commands.match(text, commands)
                self.assertIsNotNone(hit, request)
                self.assertEqual(v.route(" ".join(hit.argv[2:]))[-1],action)

    def test_not_capture(self):
        for request in ("can you not start recording", "please don't record my screen",
                        "start recording and stop recording", "how do I take a screenshot",
                        "screenshot settings", "stop recording tomorrow"):
            with self.assertRaises(ValueError, msg=request):
                v.route(request)
        self.assertEqual(v.route("Can you, um, open the browser please?"),v.route("open browser"))
        self.assertEqual(v.route("Codex explain how to start recording")[-2],"ask")

    def test_recording_scope(self):
        import capture
        with tempfile.TemporaryDirectory() as d, patch.object(capture, "RUNTIME", Path(d)), patch.object(capture,"active", return_value=False), patch.object(capture,"run") as run:
            self.assertIn("No voice",capture.perform("stop"))
            run.assert_not_called()

    def test_command_sheet(self):
        sheet = Path(__file__).with_name("COMMANDS.md").read_text().lower()
        for phrase in [*v.FIXED, *v.MEDIA, "start recording", "stop recording", "take a screenshot",
                       "cancel codex", "interrupt codex", "show transcript", "workspace", "project",
                       *(f"{verb} {name}" for name in v.APPS for verb in ("open","close"))]:
            self.assertIn(phrase, sheet, f"Document {phrase!r} in COMMANDS.md")

    def test_browser_isolation(self):
        argv = panels.launch_args(panels.BROWSER)
        self.assertEqual(argv[:5], [v.FLOAT, "run", "/usr/bin/flatpak", "run", panels.BROWSER])
        self.assertTrue(argv[5].startswith("--user-data-dir="))
        self.assertTrue(argv[5].endswith("/config/framefix-frametop"))
        self.assertEqual(panels.launch_args("org.kde.dolphin"), [v.FLOAT, "launch", "org.kde.dolphin"])

    def test_offline_sheet(self):
        import sheet
        rows = list(sheet.rows((sheet.HERE / "COMMANDS.md").read_text()))
        self.assertTrue(any("Show commands" in row[1] for row in rows))
        self.assertTrue(any("Next song" in row[1] for row in rows))
        self.assertEqual(v.route("show commands"),v.route("open command sheet"))
        self.assertEqual(v.route("show commands")[-1],panels.SHEET)
        self.assertEqual(panels.launch_args(panels.SHEET)[-2:],[str(sheet.HERE / "sheet.py"), "--viewer"])

    def test_free_sheet(self):
        from unittest.mock import Mock
        sock = Mock()
        def ask(cmd):
            if cmd == "get 7":
                return "ok " + "0 " * 15 + "tiled"
            if cmd == "head":
                return "ok 1 1.6 2 90"
            return "ok"
        sock.ask.side_effect = ask
        panels.position_sheet(sock, 7, False)
        self.assertEqual([c.args[0] for c in sock.ask.call_args_list],
                         ["get 7","anchor 7 off","head","place 7 0.0500 1.5200 2.0000 90.00 -5 0"])
        sock.reset_mock()
        sock.ask.side_effect = lambda cmd: "ok " + "0 " * 15 + "none"
        panels.position_sheet(sock, 7, False)
        sock.ask.assert_called_once_with("get 7")

    def test_refloat_sheet(self):
        docked = dict(id="sheet",panel=1,floating=False)
        floating = dict(id="sheet",panel=6,floating=True)
        with patch.object(panels.sp,"run") as run, patch.object(panels,"windows",return_value=[floating]):
            self.assertEqual(panels.float_sheet(docked),floating)
            self.assertEqual(run.call_args.args[0],[panels.FLOAT,"float","sheet"])

    def test_center_commands(self):
        self.assertEqual(v.route("Center commands"), v.route("Centre commands"))
        self.assertEqual(v.route("Center commands")[-2:], ["center",panels.SHEET])
