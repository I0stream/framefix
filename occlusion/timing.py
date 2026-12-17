#!/usr/bin/python3
"""Read only camera ring headers. Never read or persist pixel buffers."""
import math
import os
from pathlib import Path
import stat
import struct
import sys
import time

def paired(left, right, tolerance=3_000_000):
    """One-to-one matches by capture time. Dequeue times use a different clock."""
    a, b = sorted(left), sorted(right)
    i = j = 0
    while i < len(a) and j < len(b):
        delta = a[i][0] - b[j][0]
        if abs(delta) <= tolerance:
            yield abs(delta), max(a[i][2], b[j][2]) - min(a[i][1], b[j][1])
            i += 1
            j += 1
        elif delta < 0:
            i += 1
        else:
            j += 1

def collect(fd, fmt, seconds):
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid():
        raise ValueError("Unexpected ring owner or type")
    def read(layout, offset):
        return layout.unpack(os.pread(fd, layout.size, offset))
    header = read(fmt.RING_HDR, 0)
    if (header[:2] != (fmt.RING_MAGIC, fmt.RING_VERSION) or header[5] != st.st_size
            or not 2 <= header[3] <= fmt.RING_MAX_CAMS):
        raise ValueError("Invalid ring")
    cameras = []
    for i in range(header[3]):
        offset = fmt.ring_cam_offset(i)
        c = read(fmt.RING_CAM, offset)
        if c[13] & fmt.CAM_COLOR and not c[13] & fmt.CAM_DARK:
            slots, base, stride = c[7:10]
            if not (1 <= slots <= 16 and base >= header[2] and stride >= fmt.RING_SLOT.size
                    and base + slots * stride <= st.st_size):
                raise ValueError("Invalid slot geometry")
            cameras.append((offset, slots, base, stride, c[10], []))
    if len(cameras) != 2:
        raise ValueError("Need two color feeds")
    start = time.monotonic_ns()
    last = [c[4] for c in cameras]
    while time.monotonic_ns() - start < seconds * 1e9:
        for i, (offset, slots, base, stride, _, frames) in enumerate(cameras):
            latest = read(fmt.RING_CAM, offset)[10]
            for n in range(max(latest-slots+1, last[i]+1), latest+1):
                pos = base + n % slots * stride
                seq, frame, capture, dequeue, publish = read(fmt.RING_SLOT, pos)[:5]
                if (seq == 2*n+2 and frame == n and capture > 0 and start <= dequeue <= publish
                        and read(struct.Struct("<Q"), pos)[0] == seq):
                    frames.append((capture, dequeue, publish))
                    last[i] = n
        time.sleep(.002)
    return [c[-1] for c in cameras]

def report(frames, seconds):
    pairs = list(paired(*frames))
    print("Color frames", *(len(f) for f in frames), "matched", len(pairs),
          "pairs/s", round(len(pairs)/seconds, 1))
    if not pairs:
        return 1
    for name, values in zip(("Capture skew", "First dequeue to both published"), zip(*pairs)):
        data = sorted(values)
        print(name, "median/p95 ms", *(round(data[math.ceil(len(data)*p)-1]/1e6, 3) for p in (.5,.95)))
    return 0

if __name__ == "__main__":
    sys.path.insert(0, str(Path.home()/".local/share/frametop/releases/current/recorder"))
    import fhformat
    fd = os.open(fhformat.ring_path(), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        sys.exit(report(collect(fd, fhformat, 6), 6))
    finally:
        os.close(fd)
