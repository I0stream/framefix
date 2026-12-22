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


class Placement(unittest.TestCase):
    def test_turn_and_translation(self):
        from placement_check import changes, wrap
        a = dict(space="same", anchor=[0,1,0,0], eye=[0,1,0,0],
                 panels={"1": [0,1,-1,0]}, at=1)
        b = dict(a, anchor=[1,1,0,-90], panels={"1": [2,1,0,90]}, at=5)
        summary, row = changes(a,b)
        self.assertIn("Reference turn +90.00", summary)
        self.assertIn("bearing within layout +0.00", row)
        self.assertIn("facing change +90.00", row)
        self.assertEqual(wrap(-358), 2)
        self.assertIn("bearing within layout +90.00", changes(a,dict(b, anchor=a["anchor"]))[1])
        for override in (dict(space="changed"), dict(at=999), dict(panels={})):
            with self.assertRaises(ValueError):
                changes(a,dict(b, **override))
