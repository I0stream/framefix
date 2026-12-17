import unittest
from unittest.mock import Mock, patch
from pathlib import Path
import occlusion_video as video


class GuideTest(unittest.TestCase):
    def test_schedule(self):
        clock = 0
        cues = []

        def advance(seconds):
            nonlocal clock
            clock += seconds

        def display(label, kind):
            cues.append(clock)
            advance(1.7)

        proc = Mock()
        proc.poll.return_value = None
        proc.wait.return_value = 0
        with patch.object(video, "time") as timer, patch.object(video, "show", display):
            timer.monotonic.side_effect = lambda: clock
            timer.sleep.side_effect = advance
            video.guide(proc)
            self.assertEqual(cues, [0, 2.5, 5, 7.5])
            proc.poll.return_value = 1
            with self.assertRaises(RuntimeError):
                video.guide(proc)

    def test_capture(self):
        with patch.object(video, "capture") as cap, patch.object(video, "sp") as sp, \
                patch.object(video, "show"), patch.object(video, "guide"):
            cap.recording_state.return_value = "other"
            with self.assertRaises(RuntimeError):
                video.record()
            cap.recording_state.return_value = "idle"
            status = sp.run.return_value
            status.returncode = 0
            status.stdout = "inactive\nok off ready; room view on"
            with self.assertRaises(RuntimeError):
                video.record()
            sp.Popen.assert_not_called()
            status.stdout = "active\nok on ready; room view on"
            cap.filename.return_value = Path("Videos/framecorder/Framefix-test.mp4")
            sp.check_output.return_value = b"10.01"
            proc = sp.Popen.return_value.__enter__.return_value
            proc.poll.return_value = 0
            path = video.record()
            self.assertEqual(path, Path("Videos/framecorder/Occlusion-test.mp4"))
            self.assertEqual(sp.Popen.call_args.args[0][-4:], ["--no-perf-log", "--duration", "10", path])
            proc.send_signal.assert_not_called()
            sp.check_output.return_value = b"2"
            with self.assertRaises(RuntimeError):
                video.record()
