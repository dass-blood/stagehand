import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(ROOT, "cli", "stagehand.py")
BLOOD = os.environ.get("BLOOD", "blood")


def build(entry):
    """Compiles an example. Blood caches, so this is cheap when nothing changed.

    Takes a lock because a second build in the same tree cancels the first.
    """
    out = os.path.join(ROOT, "build", entry.split(".")[0])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(os.path.join(ROOT, "build", ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        done = subprocess.run([BLOOD, "build", entry, "-o", out], cwd=ROOT, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"blood build {entry} failed:\n{done.stdout}{done.stderr}")
    return out


class CliTest(unittest.TestCase):
    """Runs the real command line with private sessions and no display to fall back on."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="sh-")
        self.addCleanup(shutil.rmtree, self.dir)
        self.addCleanup(self.cli, "stop")
        self.env = {k: v for k, v in os.environ.items()
                    if k not in ("DISPLAY", "WAYLAND_DISPLAY", "WAYLAND_SOCKET")}
        self.env["STAGEHAND_DIR"] = os.path.join(self.dir, "run")

    def cli(self, *args):
        return subprocess.run([sys.executable, CLI, *map(str, args)], env=self.env, cwd=self.dir,
                              capture_output=True, text=True, timeout=60)

    def ok(self, *args):
        done = self.cli(*args)
        self.assertEqual(done.returncode, 0, f"{args}: {done.stdout}{done.stderr}")
        return done.stdout

    def refused(self, status, *args):
        done = self.cli(*args)
        self.assertEqual(done.returncode, status, f"{args}: {done.stdout}{done.stderr}")
        return done.stdout + done.stderr

    def scenario(self, *steps, name="scenario.json"):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"stagehand": 1, "steps": list(steps)}, f)
        return path
