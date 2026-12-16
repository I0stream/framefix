import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

class RecoveryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        spec = importlib.util.spec_from_file_location("guard", Path(__file__).with_name("recovery.py"))
        self.g = g = importlib.util.module_from_spec(spec)
        with patch.object(Path, "home", return_value=Path(tmp.name)):
            spec.loader.exec_module(g)
        g.NATIVE = Path("/bin/true")
        g.STATE.mkdir(parents=True)
        g.CONF.mkdir()
        g.systemctl = Mock()
        g.notify = Mock()
        g.versions = Mock(return_value="original")
        start = g.ROOT / "session/autostart.sh"
        start.parent.mkdir(parents=True)
        start.touch(mode=0o700)
        (g.CONF / "frametop.conf").write_text("AUTOSTART=1")
        g.setup()

    def test_update(self):
        g = self.g
        self.assertFalse(g.reason())
        g.versions.return_value = "changed"
        self.assertTrue(g.reason())
        g.setup()
        self.assertEqual(g.BASE.read_text(), "original")
        with patch.object(g.time, "sleep"), patch.object(g.sp, "run", side_effect=OSError("missing")):
            g.report(True)
        self.assertTrue(g.reason())
        self.assertIn("unavailable", (g.STATE / "latest.txt").read_text())
        self.assertEqual(next(g.STATE.glob("settings-*/frametop.conf")).read_text(), "AUTOSTART=1")

    def test_hold_and_resume(self):
        g = self.g
        with patch.dict(g.os.environ), patch("builtins.print"):
            for mode in ("failed", "safe"):
                g.main(mode)
                self.assertEqual(g.main("gate"), 1)
                g.main("resume")
                self.assertEqual(g.main("gate"), 0)
        g.BASE.unlink()
        self.assertTrue(g.reason())

    def test_removal(self):
        g = self.g
        g.setup(True)
        self.assertTrue(all(not p.exists() for p in g.managed()))
        self.assertFalse(g.PROGRAM.exists())
        self.assertTrue(g.BASE.exists())
        self.assertTrue((g.CONF / "frametop.conf").exists())

    def test_foreign_file(self):
        g = self.g
        path = next(iter(g.managed()))
        path.write_text("mine")
        for remove in (True, False):
            with self.assertRaises(RuntimeError):
                g.setup(remove)
        self.assertEqual(path.read_text(), "mine")
