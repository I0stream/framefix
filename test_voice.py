import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import framevoice as v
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
            self.assertEqual(len(commands), len(v.FIXED) + 12)
            hit = voice_commands.match("Frame, open browser.", commands)
            self.assertEqual(v.route(hit.argv[-1]), [v.FLOAT, "launch", "org.chromium.Chromium"])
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
        with patch.object(v,"output",return_value="org.mpris.MediaPlayer2.test"):
            self.assertTrue(v.route("pause media", desktop=True)[-1].endswith(".Pause"))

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
            self.assertEqual(data["wake_phrases"], ["HEY FRAME"])
            commands, errors = voice_commands.parse(data["commands"])
            self.assertFalse(errors)
            for phrase in ("Open browser.", "Hide screens", "Show screens", "Hide second screen", "Codex check Git"):
                hit = voice_commands.match(phrase, commands)
                self.assertIsNotNone(hit)
                self.assertEqual(v.route(" ".join(hit.argv[2:])), v.route(phrase.rstrip(".")))
