"""Seed a fresh Frametop screens installation using its own geometry."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

tool = Path(sys.argv[1]).resolve() / "layout/ft-layout"
dest = Path.home() / ".config/frametop-layout.json"
if os.path.lexists(dest):
    sys.exit("Existing layout preserved")
dest.parent.mkdir(parents=True, exist_ok=True)
layout = dict(auto=True, primary=1, mode="custom", active="Work",
              default_profile="Work", layouts={}, profiles={})
with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
    staged = Path(tmp) / ".config" / dest.name
    staged.parent.mkdir()
    env = dict(os.environ, HOME=tmp)
    def run(action):
        return subprocess.check_output([tool, action], env=env, text=True)
    for name, kind in [("Work", "arc"), ("Focus", "flat")]:
        screens = [dict(size=[1920,1080], metres=1.6) for _ in range(2)]
        staged.write_text(json.dumps(dict(mode="preset", screens=screens,
                                          preset=dict(kind=kind, distance=2.0, gap=.05, rows=1, height=0))))
        poses = json.loads(run("plan"))
        assert len(poses) == 2
        for screen, pose in zip(screens, poses):
            screen.update(pose)
            screen.update(curve=2.0, roll=0)
            screen["face"][1] = 0
        if name == "Focus":
            screens[0]["pos"][0] = 0
            screens[1]["pos"][0] = 1.65
        layout["layouts"][name] = screens
        layout["profiles"][name] = dict(hidden=[2] if name == "Focus" else [], windows=[])
    layout["screens"] = layout["layouts"]["Work"]
    staged.write_text(json.dumps(layout, indent=2))
    assert run("screen-args").count("--screen ") == 2
    assert len(json.loads(run("plan"))) == 2
    print(run("layouts"))
    os.link(staged, dest)
subprocess.run([tool, "launchers"], check=True)
