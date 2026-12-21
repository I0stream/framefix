import unittest
from height_check import compare


class ReadOnly(unittest.TestCase):
    def sample(self, final=2, panel=1.85, pin="none", hidden=False):
        heads = iter([2, final])
        class Peer:
            def ask(_, command):
                if command == "head":
                    return f"ok 0 {next(heads)} 0 0"
                return {"screens": "ok 1 1:1920x1080:1.6",
                        "concealed": "ok 1" if hidden else "ok",
                        "get 1": f"ok 0 {panel} -1 " + "0 "*12 + pin}[command]
        return compare(Peer(), {1: -.15})

    def test_match_and_difference(self):
        self.assertEqual(self.sample()[0], "MATCH")
        for y in (-3, 6):
            self.assertEqual(self.sample(panel=y)[0], "DIFFERENCE")

    def test_excluded_or_unstable(self):
        for options in [dict(final=3), dict(hidden=True), dict(pin="head"), dict(panel=float("nan"))]:
            self.assertEqual(self.sample(**options), ("INCONCLUSIVE", []))
