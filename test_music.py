import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import duck
import playback
import framevoice
import voice_commands

class Music(unittest.TestCase):
    def test_track_aliases(self):
        with tempfile.TemporaryDirectory() as d, patch.object(framevoice, "CONFIG", Path(d)/"voice"):
            framevoice.configure(True)
            commands, errors = voice_commands.parse(json.loads(framevoice.CONFIG.read_text())["commands"])
            self.assertFalse(errors)
            for phrase, method in playback.TRACK_ACTION.items():
                hit = voice_commands.match(phrase.title()+".", commands)
                self.assertIsNotNone(hit, phrase)
                with patch.object(playback,"sessions",return_value=[("chromium","Playing",[method])]) as player:
                    self.assertEqual(framevoice.route(" ".join(hit.argv[2:])), [method])
                    player.assert_called_once_with(method)

    def test_capabilities(self):
        for method in ("Next", "Previous"):
            with patch.object(playback, "buses", return_value=["unix:path=/test"]), patch.object(
                    playback, "query", side_effect=["org.mpris.MediaPlayer2.spotify", '{"data":true}', '{"data":"Playing"}']) as query:
                self.assertEqual(framevoice.route("Can you play the "+method+" song please?")[-1],method)
                self.assertEqual(query.call_args_list[1].args[-1],"CanGo"+method)

    def test_ambiguity(self):
        with patch.object(playback,"sessions",return_value=[("a","Playing",[]),("b","Playing",[])]):
            with self.assertRaises(ValueError):
                framevoice.route("next track")
        for text in ("don't skip", "next appointment", "skip this meeting", "previous project"):
            with self.assertRaises(ValueError):
                framevoice.route(text)

    def test_sheet(self):
        sheet = Path("COMMANDS.md").read_text().lower()
        for phrase in ("next song", "skip", "previous song", "previous track", "next track"):
            self.assertIn(phrase, sheet)

class Duck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "levels.json"
        self.active = {"audio": (5,[65536,40000], True), "paused": (6,[65536],False)}
        self.changed = []
        def volume(index, levels):
            self.changed.append((index,levels))
            self.active["audio"] = (index,levels,True)
        for mock in (patch.object(duck,"STATE",self.state), patch.object(duck,"streams",return_value=self.active),
                     patch.object(duck,"volume",side_effect=volume)):
            mock.start()
            self.addCleanup(mock.stop)

    def test_events(self):
        async def feed(event):
            reader = asyncio.StreamReader()
            for kind in ["wake","wake",event]:
                reader.feed_data((json.dumps({"event":kind})+"\n").encode())
            reader.feed_eof()
            await duck.listen(reader)
        for end in ("command","command_timeout","error","disconnect"):
            self.changed.clear()
            asyncio.run(feed(end))
            self.assertEqual(self.changed,[(5,[29491,18000]),(5,[65536,40000])])
            self.assertFalse(self.state.exists())

    def test_manual_change(self):
        duck.lower()
        self.active["audio"] = (5,[300,300], True)
        duck.restore()
        self.assertEqual(len(self.changed),1)

    def test_reused_id(self):
        duck.lower()
        self.active["other"] = self.active.pop("audio")
        duck.restore()
        self.assertEqual(len(self.changed),1)

    def test_watchdog(self):
        async def test():
            reader = asyncio.StreamReader()
            reader.feed_data(b'{"event":"wake"}\n')
            task = asyncio.create_task(duck.listen(reader))
            await asyncio.sleep(.05)
            self.assertEqual(len(self.changed),2)
            reader.feed_eof()
            await task
        with patch.object(duck,"LIMIT",.005):
            asyncio.run(test())
