import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import room


class Screens:
    def __init__(self):
        self.poses = {n:[n,1,-2,1,0,0,0,1,0,0,0,1] for n in (1,2)}
        self.fail = False

    def ask(self, command):
        if command=="screens":
            return "ok 2 1:100x100:1 2:100x100:1"
        op,n,*values = command.split()
        n = int(n)
        if op=="get":
            return "ok " + " ".join(map(str,self.poses[n])) + " 1 1 0 none"
        assert op=="pose" and len(values)==12
        self.poses[n] = [float(values[i*4+k]) for k in (3,0,1,2) for i in range(3)]
        if n==2 and self.fail:
            self.fail=False
            raise RuntimeError("simulated disconnect")


class TestRoom(unittest.TestCase):
    marks = [[0,1,0],[1,1,0],[0,1,2]]
    moved = [[3,2,2],[3,2,3],[1,2,2]]

    def test_rigid(self):
        point,rotate,error=room.register(self.marks,self.moved)
        self.assertLess(error,1e-6)
        self.assertAlmostEqual(point([1,2,3])[0],0)
        self.assertAlmostEqual(point([1,2,3])[1],3)
        self.assertAlmostEqual(rotate([1,0,0])[2],1)

    def test_reject(self):
        for bad in ([[0,1,0],[1,1,0],[0,1,2.2]],self.moved[::-1],[[0,0,0]]*3,
                    [[0,1,0],[1,1,0],[0,1,float("nan")]]):
            with self.assertRaises(ValueError):
                room.register(self.marks,bad)

    def test_save_restore_undo(self):
        sock=Screens()
        old=room.snapshot(sock)
        new=room.snapshot(sock)
        new[next(iter(new))][0][1]+=1
        with tempfile.TemporaryDirectory() as d,patch.object(room,"STORE",Path(d)):
            room.write("room.json",old)
            self.assertEqual((Path(d)/"room.json").stat().st_mode & 0o777,0o600)
        room.apply(sock,old,new)
        room.apply(sock,new,old)
        sock.fail=True
        with self.assertRaisesRegex(RuntimeError,"simulated disconnect"):
            room.apply(sock,old,new)
        self.assertEqual(room.snapshot(sock),old)
