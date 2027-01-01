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
    def test_stop_listening(self):
        self.assertEqual(v.route("Stop listening."), [str(v.ROOT / "voice/ft-voice"), "wake", "off"])
        with self.assertRaises(ValueError):
            v.route("stop listening tomorrow")
        with patch.object(v, "output", return_value='{"ok":true,"wake_enabled":false}') as send, patch.object(v.feedback, "tell"):
            self.assertEqual(v.execute("stop listening"), 0)
            send.assert_called_once_with(*v.WAKE_OFF)

    def test_begin_dictation(self):
        self.assertEqual(v.route("Dictate."), [v.sys.executable, v.SCRIPT, "begin-dictation"])
        with tempfile.TemporaryDirectory() as folder, patch.object(v, "HOME", Path(folder)):
            command = v.route("dictate")
            self.assertIn("Right Ctrl", v.completion(command))
            option = Path(folder) / ".config/framefix/stick-dictation"
            option.parent.mkdir(parents=True)
            option.touch()
            self.assertIn("Click right stick", v.completion(command))
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d) / "voice"):
            v.configure(True)
            commands, errors = voice_commands.parse(json.loads(v.CONFIG.read_text())["commands"])
            self.assertFalse(errors)
            for phrase, expected in [("Xbox, dictate!", command),
                                     ("Xbox dictate Hello World", [str(v.ROOT / "voice/ft-voice"), "type", "Hello World"])]:
                text, _ = voice_commands.strip_wake(phrase, ["XBOX"])
                hit = voice_commands.match(text, commands)
                self.assertEqual(v.route(" ".join(hit.argv[2:])), expected)
            with self.assertRaises(ValueError):
                v.route("begin dictation")

    def test_occlusion_off(self):
        for phrase in ("occlusion off", "turn off occlusion", "stop hand tracking"):
            self.assertEqual(v.route(phrase), v.OCCLUSION_OFF)
        with self.assertRaises(ValueError):
            v.route("turn on occlusion")

    def test_close_workspace(self):
        with patch.object(v, "output") as lookup:
            self.assertEqual(v.route("Close workspace."), [v.sys.executable, v.PANELS, "hide"])
            lookup.assert_not_called()
        sock = unittest.mock.Mock()
        panels.visibility(sock, "hide", {})
        sock.ask.assert_called_once_with("hide")
        ft = unittest.mock.Mock()
        ft.backend.return_value = "screens"
        with patch.object(panels, "reopen_workspace") as reopen, patch.object(panels, "verify_reopen") as verify:
            panels.reopen_visible(ft, {})
            reopen.assert_called_once_with({})
            verify.assert_called_once_with(ft, {})
            ft.screens_socket.return_value.ask.assert_called_once_with("show")

    def test_reopen_workspace(self):
        with patch.object(panels, "windows", side_effect=[[{}], [], []]), patch.object(panels.sp, "run") as run:
            panels.reopen_workspace({})
            self.assertEqual([c.args[0] for c in run.call_args_list],
                             [panels.launch_args(app) for app in panels.STARTERS[1:]])
            run.reset_mock()
            panels.reopen_workspace({"layouts": {panels.WORKSPACE: []}})
            run.assert_called_once_with([panels.ROOT / "layout/ft-layout", "open", panels.WORKSPACE],
                                        check=True, timeout=60)

    def test_level_windows(self):
        sock = unittest.mock.Mock()
        def reply(command):
            if command.startswith("get "):
                pin = {"1": "none", "2": "head", "4": "none"}[command.split()[1]]
                return "ok 1 2 -3 0 0 -1 0 1 0 1 0 0 1 2 0 " + pin
            return "ok"
        sock.ask.side_effect = reply
        with patch.object(panels.sp, "check_output", return_value='ok [{"floating":true,"panel":4}]'):
            panels.level_windows(sock, {"screens": [{}, {}]})
        self.assertEqual([c.args[0] for c in sock.ask.call_args_list],
                         ["get 1", "place 1 1 2 -3 90.000 0 0", "curve 1 on",
                          "get 2", "get 4", "place 4 1 2 -3 90.000 0 0", "curve 4 on"])

    def test_panel_controls(self):
        for phrase, expected in [
            ("one screen", ["reveal 1", "conceal 2", "show"]),
            ("both screens", ["reveal 1", "reveal 2", "show"]),
            ("hide steam window", ["conceal 190"]),
            ("show steam window", ["reveal 190"]),
        ]:
            calls = []
            sock = unittest.mock.Mock()
            sock.ask.side_effect = calls.append
            command = v.route(phrase)
            self.assertEqual(command[:2], [v.sys.executable, v.PANELS])
            panels.panel_action(sock, command[-1])
            self.assertEqual(calls, expected)

    def test_upstream(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"test"):
            old = {"language":"en", "wake_word":False, "wake_phrases":["OLD"], "sounds":False, "commands":[{"say":["other"],"run":["true"]}]}
            v.CONFIG.write_text(json.dumps(old))
            v.configure(True)
            v.configure(True)
            commands, errors = voice_commands.parse(json.loads(v.CONFIG.read_text())["commands"])
            self.assertFalse(errors)
            self.assertEqual(len(commands), len(v.FIXED) + len(v.MEDIA) + len(v.phrases.LEADS) + 15)
            self.assertIsNone(voice_commands.match("Frame, open browser.", commands))
            hit = voice_commands.match("Old, open browser.", commands)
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
        sock.ask.side_effect = lambda cmd: "ok " + "0 " * 15 + "tiled" if cmd == "get 3" else "ok 3 tile 0" if cmd == "tiles" else "ok always 1 60"
        win = dict(id="one", panel=3, activeAt=1, floating=True)
        layout = {"screens":[{},{}]}
        with patch.object(panels,"windows",return_value=[win, dict(win,id="two",activeAt=2)]), patch.object(panels.sp,"run") as run:
            panels.open_app(sock, "org.chromium.Chromium", layout)
            run.assert_called_once_with([v.FLOAT, "activate", "two"], check=True, timeout=6)
            self.assertEqual([call.args[0] for call in sock.ask.call_args_list],
                             ["state","conceal 1","conceal 2","tiles","stay 3 on","get 3","curve 3 on","show"])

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

    def test_preserve_wake(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"voice"):
            v.CONFIG.write_text(json.dumps({"wake_phrases": ["FRAME"], "sounds": False}))
            v.configure(True)
            data = json.loads(v.CONFIG.read_text())
            self.assertEqual(data["wake_phrases"], ["FRAME"])
            self.assertFalse(data["sounds"])

    def test_voice_shortcut(self):
        import codex_voice
        with patch.object(codex_voice.time, "sleep"), patch.object(v.sp, "run") as send, \
                patch.object(v.sp, "check_output", return_value="Trust project?") as screen:
            codex_voice.start_voice(["tmux", "-L", "test"])
            send.assert_not_called()
            screen.return_value = "Codex\n› Ask anything"
            codex_voice.start_voice(["tmux", "-L", "test"])
            send.assert_called_once_with(["tmux", "-L", "test", "send-keys", "F8"], check=True)

    def test_apply_wake(self):
        import sheet
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"voice"), \
                patch.object(v.feedback, "tell") as tell, patch.object(v, "output", return_value='{"ok":true}') as run:
            v.CONFIG.write_text(json.dumps({"wake_phrases":["XBOX","HELLO"],"wake_word":False}))
            sheet.save_wake("Hey Atlas")
            run.assert_called_once_with(str(v.ROOT / "voice/ft-voice"), "reload")
            data = json.loads(v.CONFIG.read_text())
            self.assertFalse(data["wake_word"])
            self.assertEqual(data["wake_phrases"], ["HEY ATLAS","HELLO"])
            run.side_effect = OSError
            sheet.save_wake("Xbox")
            self.assertEqual(tell.call_args.args[-1], "error")
            self.assertEqual(json.loads(v.CONFIG.read_text())["wake_phrases"], ["XBOX","HELLO"])

    def test_custom_launch(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"voice"):
            v.configure(True, "Hey Atlas")
            v.configure(True)
            data = json.loads(v.CONFIG.read_text())
            self.assertEqual(data["wake_phrases"], ["HEY ATLAS"])
            commands, errors = voice_commands.parse(data["commands"])
            self.assertFalse(errors)
            self.assertIsNone(voice_commands.match("Xbox open codex", commands))
            for suffix in ("", " voice"):
                hit = voice_commands.match("Hey Atlas open codex" + suffix, commands)
                argv = v.route(hit.argv[-1])
                self.assertEqual(argv[:5], [v.FLOAT, "run", "/usr/bin/konsole", "--separate", "-e"])
                self.assertEqual(argv[-1], str(Path(v.SCRIPT).parent / "codex_voice.py") if suffix else str(Path(v.SCRIPT).parent))
            for invalid in ("", "hey; reboot", "x"*49):
                with self.assertRaises(ValueError):
                    v.configure(True, invalid)
            self.assertEqual(json.loads(v.CONFIG.read_text()), data)

    def test_wake(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"voice"):
            v.configure(True)
            data = json.loads(v.CONFIG.read_text())
            self.assertTrue(data["wake_word"] and data["sounds"])
            self.assertEqual(data["wake_phrases"], ["XBOX"])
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

    def test_konsole_answers(self):
        import confirm
        menu = ("› 1. Yes, proceed (y)\n  2. Yes, and remember this choice\n"
                "  3. No, and tell Codex what to do differently (esc)\n"
                "Press enter to confirm or esc to cancel")
        for word, key in (("yes", "y"), ("no", "\x1b")):
            self.assertEqual(v.route(word+"!"),[v.sys.executable,v.CONFIRM,word])
            session = unittest.mock.Mock()
            session.getAllDisplayedText.return_value = menu
            with patch.object(confirm,"target",return_value=((1,"2",3,4), session, ())), \
                    patch.object(confirm,"active",return_value=[("2",3,4,session)]), \
                    patch.object(confirm,"focused_panel",return_value=1), \
                    patch.object(confirm.socket,"socket") as create:
                relay = create.return_value.__enter__.return_value
                relay.recv.return_value = b"ok focus=1 typing=desktop keys=- mods=- lost=- waiting=-"
                confirm.respond(word)
                code = 21 if word=="yes" else 1
                self.assertEqual([c.args[0] for c in relay.send.call_args_list],
                                 [b"keys",f"key {code} 1".encode(),f"key {code} 0".encode()])
                relay.reset_mock()
                session.reset_mock()
                session.getAllDisplayedText.side_effect = [menu, menu+" changed"]
                with self.assertRaises(ValueError):
                    confirm.respond(word)
                relay.send.assert_not_called()
                for field, value in ((b"desktop", b"steam"), (b"desktop", b"remote"),
                                     (b"focus=1", b"focus=2"), (b"mods=-", b"mods=Shift"),
                                     (b"keys=-", b"keys=21")):
                    relay.reset_mock()
                    relay.recv.return_value = b"ok focus=1 typing=desktop keys=- mods=- lost=- waiting=-".replace(field, value)
                    with self.assertRaises(ValueError):
                        confirm.keypress(relay,1,key)
                    relay.send.assert_called_once_with(b"keys")
        for phrase in ("yes please", "please yes", "no yes", "yes no", "no thanks"):
            with self.assertRaises(ValueError):
                v.route(phrase)
        for invalid in ("$ ", "Proceed? [y/N]", menu+"\n$ ", menu+"\n"+menu):
            self.assertIsNone(confirm.shortcut(invalid,"yes"))

    def test_capture_speech(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, "CONFIG", Path(d)/"voice"):
            v.configure(True)
            commands, errors = voice_commands.parse(json.loads(v.CONFIG.read_text())["commands"])
            self.assertFalse(errors)
            for request, action in [
                ("Xbox can you uhh do the thing, like uh make a screenshot", "screenshot"),
                ("Can you take a screen shot for me?", "screenshot"),
                ("Grab a quick screenshot please.", "screenshot"),
                ("Start a recording", "start"), ("Record my screen", "start"),
                ("Please stop the screen recording", "stop"), ("Finish recording", "stop")]:
                text, _ = voice_commands.strip_wake(request, ["XBOX"])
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

    def test_recorder_status(self):
        import capture
        from unittest.mock import Mock
        for state, busy, expected in [("active", 1, "running"), ("inactive", 0, "other"),
                                      ("inactive", 1, "idle"), ("deactivating", 1, "changing"),
                                      ("", 1, "unknown")]:
            with patch.object(capture.sp, "run", side_effect=[Mock(stdout=state), Mock(returncode=busy)]):
                self.assertEqual(capture.recording_state(), expected)

    def test_recording_scope(self):
        import capture
        with tempfile.TemporaryDirectory() as d, patch.object(capture, "RUNTIME", Path(d)), patch.object(capture,"active", return_value=False), patch.object(capture,"run") as run:
            self.assertIn("No Framefix",capture.perform("stop"))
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

    def test_tray_entry(self):
        import sheet
        with tempfile.TemporaryDirectory() as d, patch.object(sheet.subprocess, "run"):
            entry = Path(d) / "autostart" / "framefix-commands.desktop"
            with patch.object(sheet, "AUTOSTART", entry):
                sheet.tray_entry()
                self.assertIn(f'Exec="{sheet.TRAY}" "{sheet.HERE}"', entry.read_text())
                sheet.tray_entry(True)
                self.assertFalse(entry.exists())
                entry.write_text("unmanaged")
                for remove in (True, False):
                    with self.assertRaises(RuntimeError):
                        sheet.tray_entry(remove)
                self.assertEqual(entry.read_text(), "unmanaged")

    def test_offline_sheet(self):
        import sheet
        rows = list(sheet.rows((sheet.HERE / "COMMANDS.md").read_text()))
        self.assertTrue(any("Show commands" in row[1] for row in rows))
        self.assertTrue(any("Next song" in row[1] for row in rows))
        self.assertEqual(v.route("show commands"),v.route("open command sheet"))
        self.assertEqual(v.route("show commands")[-1],panels.SHEET)
        self.assertEqual(panels.launch_args(panels.SHEET, center=True)[-2:],[str(sheet.HERE / "sheet.py"), "--viewer"])

    def test_desktop_sheet(self):
        from unittest.mock import Mock
        docked = dict(id="sheet", panel=1, floating=False, activeAt=1)
        floating = dict(docked, panel=6, floating=True)
        for existing in ([], [docked], [floating]):
            with self.subTest(existing=existing), patch.object(panels.sp, "run") as run, \
                    patch.object(panels, "windows", side_effect=[existing, [docked]]), \
                    patch.object(panels.time, "sleep"):
                sock = Mock()
                panels.open_app(sock, panels.SHEET, {"screens": [{}]})
                commands = [c.args[0] for c in run.call_args_list]
                self.assertIn([panels.FLOAT, "activate", "sheet"], commands)
                if not existing:
                    self.assertIn([panels.FLOAT, "launch", "framefix-sheet-viewer", "screen=1"], commands)
                elif existing[0]["floating"]:
                    self.assertIn([panels.FLOAT, "dock", "sheet"], commands)
                else:
                    self.assertEqual(len(commands), 1)
                self.assertEqual([c.args[0] for c in sock.ask.call_args_list], ["reveal 1", "show"])

    def test_viewer_entry(self):
        import sheet
        with tempfile.TemporaryDirectory() as folder:
            viewer = Path(folder) / sheet.VIEWER.name
            with patch.object(sheet, "VIEWER", viewer):
                sheet.viewer_entry()
                self.assertIn("NoDisplay=true", viewer.read_text())
                self.assertIn('sheet.py" --viewer', viewer.read_text())
                sheet.viewer_entry(True)
                self.assertFalse(viewer.exists())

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
                         ["get 7","anchor 7 off","head","place 7 0.0500 1.5200 2.0000 90.00 0 0"])
        sock.reset_mock()
        sock.ask.side_effect = lambda cmd: "ok " + "0 " * 15 + "none"
        panels.position_sheet(sock, 7, False)
        sock.ask.assert_called_once_with("get 7")

    def test_refloat_sheet(self):
        docked = dict(id="sheet",panel=1,floating=False)
        floating = dict(id="sheet",panel=6,floating=True)
        with patch.object(panels.sp,"run") as run, patch.object(panels,"windows",return_value=[floating]):
            self.assertEqual(panels.set_sheet_mode(docked, True),floating)
            self.assertEqual(run.call_args.args[0],[panels.FLOAT,"float","sheet"])

    def test_center_commands(self):
        self.assertEqual(v.route("Center commands"), v.route("Centre commands"))
        self.assertEqual(v.route("Center commands")[-2:], ["center",panels.SHEET])


class WorkspaceRecovery(unittest.TestCase):
    def setUp(self):
        import workspace
        self.ws = workspace
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        browser = patch.object(workspace.browser_tabs, "PROFILE", Path(temp.name))
        browser.start()
        self.addCleanup(browser.stop)
        state = patch.object(workspace, "STATE", Path(temp.name) / "private/workspace.json")
        state.start()
        self.addCleanup(state.stop)
        self.profile = {"windows": [{"app": app} for app in panels.STARTERS[:2]]}

    def test_restore_missing_only(self):
        ws = self.ws
        tabs = [dict(cwd="/tmp", title="One", active=True, thread=None),
                dict(cwd="/", title="Two", active=False, thread=None)]
        with patch.object(ws.confirm, "connection", return_value=(1, 2)), \
                patch.object(ws, "interfaces", return_value=[1]), \
                patch.object(ws, "capture_window", return_value=tabs):
            ws.save(self.profile, lambda app: [{"pid": 5, "panel": 1}])
        self.assertEqual(ws.STATE.stat().st_mode & 0o777, 0o600)
        with patch.object(ws, "launch", return_value={"pid": 6, "id": "new"}) as launch, \
                patch.object(ws.confirm, "connection", return_value=(1, 2)), \
                patch.object(ws, "interfaces", return_value=iter([1])), \
                patch.object(ws, "populate") as populate:
            ws.restore(self.profile, lambda app: [], panels.launch_args, panels.FLOAT)
            self.assertEqual(launch.call_count, 2)
            self.assertEqual(launch.call_args_list[0].args[0][-1], "--restore-last-session")
            self.assertEqual(launch.call_args.args[0][-2:], ["--workdir", "/tmp"])
            populate.assert_called_once_with((1, 2), 1, tabs)
            launch.reset_mock()
            ws.restore(self.profile, lambda app: [{"id": "live"}], panels.launch_args, panels.FLOAT)
            self.profile["windows"].reverse()
            ws.restore(self.profile, lambda app: [], panels.launch_args, panels.FLOAT)
            ws.STATE.write_text("{")
            ws.restore(self.profile, lambda app: [], panels.launch_args, panels.FLOAT)
            launch.assert_not_called()

    def test_session_identity(self):
        ws = self.ws
        proc = ws.STATE.parent
        (proc / "fd").mkdir(parents=True)
        (proc / "comm").write_text("codex")
        thread = "12345678-aaaa-bbbb-cccc-123456789012"
        (proc / "fd/1").symlink_to(f"rollout-day-{thread}.jsonl")
        self.assertEqual(ws.thread_id(proc), thread)
        (proc / "fd/2").symlink_to(f"rollout-day-{thread.upper()}.jsonl")
        self.assertIsNone(ws.thread_id(proc))

    def test_browser_journal(self):
        import struct
        import browser_tabs as browser
        folder = browser.PROFILE / "Default/Sessions"
        folder.mkdir(parents=True)
        (browser.PROFILE / "SingletonLock").symlink_to("synthetic")
        journal = folder / "Session_123"
        def record(command, payload):
            return struct.pack("<HB", len(payload) + 1, command) + payload

        def pair(command, a, b):
            return record(command, struct.pack("<ii", a, b))

        data = b"SNSS\x03\0\0\0"
        for tab, url in enumerate([b"https://one.test/", b"https://two.test/?a=1&b=2",
                                   b"https://closed.test/", b"file:///private", b"https://u:p@host/"]):
            data += pair(0, 9, tab) + pair(2, tab, tab)
            data += record(6, struct.pack("<iiii", 12 + len(url), tab, 3, len(url)) + url)
            data += pair(7, tab, 3)
        data += pair(8, 9, 1) + pair(16, 2, 0)
        journal.write_bytes(data)
        groups = browser.snapshot(1)
        self.assertEqual(groups, [["https://two.test/?a=1&b=2", "https://one.test/"]])
        paths = browser.links(groups[0])
        self.assertNotIn("two.test", str(paths))
        link = Path.from_uri(paths[0])
        self.assertEqual(link.stat().st_mode & 0o777, 0o600)
        self.assertIn("a=1&amp;b=2", link.read_text())
        browser.clear_links()
        self.assertFalse(link.exists())
        journal.write_bytes(data[:-1])
        self.assertEqual(browser.snapshot(1), [])
        journal.write_bytes(b"SNSS\x05" + data[5:])
        self.assertEqual(browser.snapshot(1), [])

    def test_partial_save_no_second_success(self):
        with patch.object(v.sp, "run") as run, patch.object(v.feedback, "tell") as tell:
            run.return_value.returncode = 12
            self.assertEqual(v.execute("save workspace"), 0)
            tell.assert_not_called()
