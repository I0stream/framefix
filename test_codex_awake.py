import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import codex_awake as awake


class Power(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_reserve(self):
        self.assertFalse(awake.charged(self.root))
        battery = self.root / "battery"
        battery.mkdir()
        (battery / "type").write_text("Battery")
        self.assertFalse(awake.charged(self.root))
        for value in ["16", "15", "14", "0", "-1", "101", "unknown", "100"]:
            (battery / "capacity").write_text(value)
            self.assertEqual(awake.charged(self.root), value in ("16", "100"))

    def test_turns(self):
        first, second = self.root / "a", self.root / "b"
        cache = {}

        def event(path, kind):
            with path.open("a") as out:
                out.write('{"timestamp":"now","ordinal":2,"type":"event_msg","payload":{"type":"'
                          + kind + '"}}\n')

        with patch.object(awake, "sessions", return_value=[first, second]) as live:
            event(first, "task_started")
            self.assertTrue(awake.working(cache))
            event(second, "task_started")
            event(first, "task_complete")
            self.assertTrue(awake.working(cache))
            event(second, "turn_aborted")
            self.assertFalse(awake.working(cache))
            event(first, "task_started")
            event(first, "x" * 150000)
            self.assertTrue(awake.working(cache))
            live.return_value = []
            self.assertFalse(awake.working(cache))

    def test_release(self):
        guard = awake.Guard()
        guard.locks.append(os.open(os.devnull, os.O_RDONLY))
        guard.update(False)
        guard.update(False)
        self.assertFalse(guard.locks)
