import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import fhformat as fmt
import timing

class Timing(unittest.TestCase):
    def test_pair_once(self):
        a = [(10, 10, 30), (11, 11, 20), (30, 40, 60)]
        b = [(12, 20, 34), (34, 45, 70)]
        self.assertEqual(list(timing.paired(a,b,3)), [(2,24)])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(timing.report([a,[]],1),1)

    def test_metadata_only(self):
        header = 64 + 160*8
        size = header + 4*128
        with tempfile.TemporaryFile() as ring:
            ring.truncate(size)
            ring.write(fmt.RING_HDR.pack(fmt.RING_MAGIC,1,header,2,0,size,1,1))
            for i in range(2):
                base = header + 256*i
                ring.seek(fmt.ring_cam_offset(i))
                ring.write(fmt.RING_CAM.pack(b"",b"",0,0,8,8,8,2,base,128,0,0,0,2,0))
            def publish(_):
                for i in range(2):
                    base = header + 256*i
                    os.pwrite(ring.fileno(),fmt.RING_SLOT.pack(4,1,20+i,25,30,0,0),base+128)
                    os.pwrite(ring.fileno(),(1).to_bytes(8,"little"),fmt.ring_cam_offset(i)+104)
            ring.flush()
            with patch.object(timing.time,"monotonic_ns",side_effect=[1,2,3,10**10]), \
                    patch.object(timing.time,"sleep",side_effect=publish):
                frames=timing.collect(ring.fileno(),fmt,1)
            self.assertEqual(frames,[[(20,25,30)],[(21,25,30)]])

if __name__ == "__main__":
    unittest.main()
