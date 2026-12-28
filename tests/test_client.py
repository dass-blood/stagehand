"""The client against apps that misbehave, played by small Python stand-ins."""

import json
import os
import socket
import sys
import time
import unittest

from support import CliTest

READY = 'say({"event": "ready", "protocol": 1})'
PRELUDE = """#!%s
import json, os, sys, time
def say(m): print(json.dumps(m), flush=True)
def ok(line, **more): say({"seq": json.loads(line)["seq"], "ok": True, **more})
""" % sys.executable


class Misbehaving(CliTest):
    def app(self, *body):
        path = os.path.join(self.dir, "app")
        with open(path, "w") as f:
            f.write(PRELUDE + "\n".join(body) + "\n")
        os.chmod(path, 0o755)
        return path

    def test_crash_reports_status_and_stderr(self):
        app = self.app(READY, "sys.stdin.readline()", "sys.stderr.write('index out of range\\n')", "sys.exit(7)")
        out = self.refused(3, "run", app, self.scenario({"op": "tree"}))
        self.assertIn("exited with status 7", out)
        self.assertIn("| index out of range", out)
        self.assertIn("FAIL   1  tree", out)

    def test_crash_ends_the_session(self):
        self.ok("launch", self.app(READY, "sys.stdin.readline()", "os.abort()"))
        self.assertIn("killed by SIGABRT", self.refused(3, "tree"))
        self.assertIn("no_session", self.refused(3, "tree"))

    def test_hang_is_killed(self):
        app = self.app(READY, "open('pid', 'w').write(str(os.getpid()))", "time.sleep(60)")
        self.assertIn("did not answer tree within 0.5s",
                      self.refused(3, "run", app, self.scenario({"op": "tree"}), "--timeout", "0.5"))
        with open(os.path.join(self.dir, "pid")) as f:
            pid = int(f.read())
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)

    def test_app_without_the_harness(self):
        scenario = self.scenario({"op": "tree"})
        self.assertIn("stagehand.serve", self.refused(3, "run", self.app("time.sleep(60)"), scenario, "--timeout", "0.5"))
        self.assertIn("stagehand.serve", self.refused(3, "launch", self.app("print('hi')"), "--timeout", "5"))

    def test_newer_protocol_is_refused(self):
        app = self.app('say({"event": "ready", "protocol": 2})', "time.sleep(60)")
        self.assertIn("speaks protocol 2", self.refused(3, "launch", app))

    def test_app_output_on_stdout_is_not_mistaken_for_a_reply(self):
        app = self.app("print('starting')", READY, "for line in sys.stdin:", "    print('{\"ok\": false}')",
                       "    print('noise')", "    ok(line)", "    if 'quit' in line: break")
        self.ok("run", app, self.scenario({"op": "tree"}, {"op": "tree"}))

    def test_bad_exit_after_quit_fails_the_run(self):
        app = self.app(READY, "for line in sys.stdin:", "    ok(line)", "    if 'quit' in line: sys.exit(1)")
        out = self.refused(3, "run", app, self.scenario({"op": "tree"}))
        self.assertIn("exited with status 1", out)
        self.assertIn("failed: 1 of 1 steps", out)

    def test_arguments_reach_the_app(self):
        app = self.app("open('args', 'w').write(json.dumps(sys.argv[1:]))", READY,
                       "for line in sys.stdin:", "    ok(line)", "    if 'quit' in line: break")
        self.ok("launch", app, "--arg=--verbose", "--arg", "a b")
        with open(os.path.join(self.dir, "args")) as f:
            self.assertEqual(json.load(f), ["--verbose", "a b"])

    def test_bad_scenarios(self):
        app = self.app("raise SystemExit('must not start')")
        for text in ["", "[]", "{}", '{"stagehand": 2, "steps": [{"op": "tree"}]}', '{"stagehand": 1, "steps": []}',
                     '{"stagehand": 1, "steps": [{"op": "quit"}]}', '{"stagehand": 1, "steps": [{"op": []}]}',
                     '{"stagehand": 1, "steps": [{"op": "tree"}], "extra": 1}']:
            path = os.path.join(self.dir, "bad.json")
            with open(path, "w") as f:
                f.write(text)
            with self.subTest(text):
                self.assertIn("bad_request", self.refused(2, "run", app, path))
        self.assertIn("cannot read", self.refused(2, "run", app, "missing.json"))
        self.assertIn("no such program", self.refused(3, "launch", "./missing"))

    def test_stale_socket_from_a_dead_broker_is_replaced(self):
        os.mkdir(self.env["STAGEHAND_DIR"], 0o700)
        with socket.socket(socket.AF_UNIX) as s:
            s.bind(os.path.join(self.env["STAGEHAND_DIR"], "default.sock"))
        self.assertIn("no_session", self.refused(3, "tree"))
        app = self.app(READY, "for line in sys.stdin:", "    ok(line, tree=[])", "    if 'quit' in line: break")
        self.ok("launch", app)
        self.assertIn("already running", self.refused(3, "launch", app))
        self.ok("tree")

    def test_socket_speaks_the_line_protocol(self):
        app = self.app(READY, "for line in sys.stdin:", "    ok(line, tree=[])", "    if 'quit' in line: break")
        self.ok("launch", app)
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(os.path.join(self.env["STAGEHAND_DIR"], "default.sock"))
            with s.makefile("rw") as f:
                f.write('{"op": "tree"}\nnonsense\n{"op": "tree"}\n')
                f.flush()
                replies = [json.loads(f.readline()) for _ in range(3)]
        self.assertEqual([r["ok"] for r in replies], [True, False, True])


if __name__ == "__main__":
    unittest.main()
