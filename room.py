"""Local landmark registration for standing-space desktop panels."""
from contextlib import closing
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

STORE = Path.home() / ".local/state/framefix/room"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def register(old, new):
    """Least-squares gravity-aligned rigid transform. Never fit scale or reflection."""
    for points in (old, new):
        require(len(points) == 3 and all(len(p) == 3 and all(map(math.isfinite, p)) for p in points),
                "Expected three finite positions")
        a, b, c = points
        dx, dz = b[0]-a[0], b[2]-a[2]
        span = math.hypot(dx, dz)
        require(span >= .7 and abs(dx*(c[2]-a[2])-dz*(c[0]-a[0])) >= .35*span,
                "Spread landmarks farther apart and use a triangle")
    def centroid(points):
        return [sum(axis)/3 for axis in zip(*points)]
    left, right = centroid(old), centroid(new)
    dot = cross = 0
    for p, q in zip(old, new):
        x, z = p[0]-left[0], p[2]-left[2]
        u, v = q[0]-right[0], q[2]-right[2]
        dot += x*u+z*v
        cross += x*v-z*u
    yaw = math.atan2(cross, dot)
    co, si = math.cos(yaw), math.sin(yaw)

    def rotate(p):
        x, y, z = p
        return [co*x-si*z, y, si*x+co*z]

    def point(p):
        delta = rotate([x-y for x,y in zip(p,left)])
        return [x+y for x,y in zip(delta,right)]

    error = max(math.dist(point(p), q) for p,q in zip(old,new))
    require(error <= .018, "Room mismatch or inaccurate points. No restore.")
    return point, rotate, error


def validate(pose):
    require(len(pose) == 4 and all(len(v) == 3 and all(map(math.isfinite, v)) for v in pose),
            "Invalid screen pose")
    _, a, b, c = pose
    cross = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
    require(all(abs(math.hypot(*v)-1)<.005 for v in pose[1:]) and math.dist(cross,c)<.005,
            "Invalid screen axes")
    return pose


def snapshot(sock):
    screens = {}
    for item in sock.ask("screens").split()[2:]:
        n = int(item.split(":")[0])
        require(1 <= n <= 3, "Use only desktop screens 1 to 3")
        state = sock.ask(f"get {n}").split()
        require(len(state)>16 and state[16]=="none", "Choose In the Room on each desktop first")
        screens[item] = validate([list(map(float,state[i:i+3])) for i in (1,4,7,10)])
    require(screens, "No desktop screens")
    return screens


def write(name, data):
    STORE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=STORE, delete=False) as tmp:
        json.dump(data, tmp, allow_nan=False)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, STORE/name)
    require(json.loads((STORE/name).read_text()) == data, "Backup verification failed")


def close_enough(a, b):
    return a.keys()==b.keys() and all(math.dist(x,y)<.005 for k in a
                                     for x,y in zip(validate(a[k]),validate(b[k])))


def apply(sock, before, target):
    require(before.keys()==target.keys(), "Screen configuration changed")
    for pose in target.values():
        validate(pose)
    def send(key, pose):
        matrix = [pose[k][i] for i in range(3) for k in (1,2,3,0)]
        sock.ask("pose " + key.split(":")[0] + " " + " ".join(f"{x:.7f}" for x in matrix))
    require(close_enough(snapshot(sock), before), "Layout changed during confirmation")
    changed = []
    try:
        for key, pose in target.items():
            changed.append(key)
            send(key, pose)
        require(close_enough(snapshot(sock), target), "Screen placement did not settle")
    except BaseException:
        for key in reversed(changed):
            send(key, before[key])
        require(close_enough(snapshot(sock), before), "Rollback incomplete. Use Native Desktop.")
        raise


def landmarks(tool):
    points = []
    for name in "ABCA":
        input(f"Rest the left controller in the same orientation on mark {name}. Press Enter and hold still. ")
        values = subprocess.check_output([tool], text=True, timeout=8).split()
        points.append(list(map(float,values)))
    require(math.dist(points[0],points.pop()) < .015, "Reference moved during capture")
    register(points, points)
    return points


def main(action, tool):
    import ft_layout
    require(ft_layout.backend()=="screens" and not ft_layout.streams_only(), "Requires a Frametop desktop")
    with closing(ft_layout.screens_socket()) as sock:
        before = snapshot(sock)
        if action=="undo":
            data = json.loads((STORE/"undo.json").read_text())
            require(close_enough(before,data["after"]), "Undo requires the last restored layout")
            target = data["before"]
        else:
            points = landmarks(tool)
            if action=="save":
                require(close_enough(before,snapshot(sock)), "Layout moved during capture")
                if (STORE/"room.json").exists():
                    require(input("Type replace to overwrite your room: ")=="replace", "Cancelled")
                    write("previous.json", json.loads((STORE/"room.json").read_text()))
                write("room.json", {"marks":points,"screens":before})
                print("Room saved locally")
                return
            data = json.loads((STORE/"room.json").read_text())
            point, rotate, residual = register(data["marks"],points)
            target = {k:[point(p[0]), *map(rotate,p[1:])] for k,p in data["screens"].items()}
            require(before.keys()==target.keys(), "Reopen the same desktop screens first")
            print(f"Maximum landmark error {residual*1000:.1f} mm")
        for key,p in target.items():
            print(f"Screen {key.split(':')[0]} would move {math.dist(before[key][0],p[0]):.2f} m")
        require(input("Type apply to move the screens: ")=="apply", "Cancelled")
        if action!="undo":
            write("undo.json", {"before":before,"after":target})
        apply(sock,before,target)
        print("Screen poses verified")


if __name__=="__main__":
    try:
        main(*sys.argv[1:])
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,EOFError) as error:
        sys.exit(f"Room operation stopped. {error}")
