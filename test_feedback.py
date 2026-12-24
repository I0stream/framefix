import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import capture
import feedback
import framevoice

class Feedback(unittest.TestCase):
    def test_mic_selection(self):
        with tempfile.TemporaryDirectory() as d, patch.object(capture,"UI_CONFIG",Path(d)/"ui"), \
                patch.object(capture, "SPLIT", Path(d)/"split"):
            self.assertEqual(capture.mic_options("start"), [])
            self.assertEqual(capture.mic_options("mic"), ["--mic"])
            capture.UI_CONFIG.write_text("mic=true\nsplit_audio=true\nmic_source=test source\n")
            self.assertEqual(capture.mic_options("start"), ["--mic","--mic-track","--mic-source=test source"])
            self.assertEqual(capture.mic_options("silent"), [])
            for phrase, action in (("start recording with my microphone","mic"),
                                   ("record my screen without a mic","silent")):
                self.assertEqual(framevoice.route(phrase)[-1],action)
            with self.assertRaises(ValueError):
                framevoice.route("don't start recording with mic")

    def test_split_audio(self):
        with tempfile.TemporaryDirectory() as d, patch.object(capture, "SPLIT", Path(d)/"split"), \
                patch.object(capture, "UI_CONFIG", Path(d)/"ui"), patch.object(capture.sp, "check_output") as sources:
            capture.UI_CONFIG.write_text("mic=false\nmic_source=external\n")
            capture.SPLIT.touch()
            node = "alsa_input.platform-sound.HiFi__Mic__source"
            sources.return_value = "1 external\n2 " + node
            for action in ("start", "mic"):
                self.assertEqual(capture.mic_options(action), ["--mic", "--mic-track", "--mic-source=" + node])
            sources.return_value = "1 external"
            self.assertEqual(capture.mic_options("silent"), [])
            with self.assertRaises(RuntimeError):
                capture.mic_options("start")
            capture.SPLIT.unlink()
            self.assertEqual(capture.mic_options("start"), [])

    def test_single_cue(self):
        for action, result, kind in [
            ("start","Recording started · Separate mic · sample.mp4","start"),
            ("mic","Recording started + mic · sample.mp4","start"),
            ("silent","Recording started · No mic · sample.mp4","start"),
            ("stop","Recording saved · sample.mp4","stop"),
            ("screenshot","Screenshot saved · sample.png","screenshot"),
            ("stop","Recording stopped · Save unverified","error"),
            ("start","Framecorder is busy","error")]:
            with patch.object(capture,"perform",return_value=result), patch.object(feedback,"tell") as cue, \
                    patch.object(capture.os,"umask"), patch.dict(capture.os.environ), patch("builtins.print"):
                self.assertEqual(capture.execute(action), int(kind=="error"))
                cue.assert_called_once()
                self.assertEqual(cue.call_args.args[1],kind)
                self.assertNotIn("sample",cue.call_args.args[0])

    def test_stop_requires_video(self):
        with tempfile.TemporaryDirectory() as d, patch.object(capture,"RUNTIME",Path(d)), \
                patch.object(capture,"run"), patch.object(capture,"active",return_value=True):
            marker=Path(d)/"framefix-recording-name"
            marker.write_text("Framefix-test.mp4")
            self.assertIn("unverified",capture.perform("stop",Path(d)))
            marker.write_text("Framefix-test.mp4")
            with patch.object(capture,"has_video",return_value=True):
                self.assertIn("Recording saved",capture.perform("stop",Path(d)))

    def test_no_false_confirmation(self):
        with patch.object(feedback,"tell") as cue, patch.object(framevoice.sp,"run",side_effect=OSError):
            self.assertEqual(framevoice.execute("hide screens"),1)
            cue.assert_called_once_with("Command failed or unclear","error")
        self.assertEqual(len({feedback.tone(k) for k in feedback.NOTES}),5)

    def test_feedback_failure_is_nonfatal(self):
        with patch.object(feedback.sp,"run",side_effect=OSError), patch.object(feedback,"CONFIG",Path("/nonexistent")):
            feedback.tell("Test")
