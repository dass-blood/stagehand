#!/usr/bin/env python3
"""Drive a Blood pkg/ui app that was built with the stagehand harness.

`run` starts an app, replays one scenario file and stops it. `launch` keeps an app running
between commands: a broker process holds the app's pipes and accepts the same line protocol on a
Unix socket. See docs/protocol.md.
"""

import argparse
import collections
import fcntl
import json
import os
import queue
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time

PROTOCOL = 1
SCENARIO_VERSION = 1
SELECTOR_KEYS = ("role", "name", "name_contains", "path", "id", "index")
STEP_OPS = ("click", "type", "key", "scroll", "expect", "advance", "tree")
RECORDED_OPS = ("click", "type", "key", "scroll", "expect", "advance")

EXIT_FAILED = 1  # a step or assertion failed
EXIT_USAGE = 2  # bad arguments, scenario or request
EXIT_APP = 3  # no session, or the app crashed, hung or never answered

EXIT_BY_CODE = {"bad_request": EXIT_USAGE, "app_exited": EXIT_APP, "timeout": EXIT_APP,
                "no_session": EXIT_APP, "launch_failed": EXIT_APP}


class Problem(Exception):
    """A failure in the same shape as a harness error."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

    def reply(self):
        return {"ok": False, "error": {"code": self.code, "message": str(self)}}


# --- the app process -------------------------------------------------------------------------


class App:
    def __init__(self, argv, timeout):
        self.timeout = timeout
        self.seq = 0
        self.lines = queue.Queue()
        self.stderr = collections.deque(maxlen=20)
        program = os.path.abspath(argv[0]) if os.path.isfile(argv[0]) else shutil.which(argv[0])
        if not program:
            raise Problem("launch_failed", f"no such program: {argv[0]}")
        try:
            self.proc = subprocess.Popen(
                [program, *argv[1:]], env={**os.environ, "STAGEHAND": "1"},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError as e:
            raise Problem("launch_failed", f"cannot start {program}: {e.strerror}") from None
        self.readers = [threading.Thread(target=self._read_stdout, daemon=True),
                        threading.Thread(target=self._read_stderr, daemon=True)]
        for t in self.readers:
            t.start()
        try:
            hello = self._next(lambda m: m.get("event") == "ready", "say it was ready")
        except Problem as e:
            self.kill()
            raise Problem("launch_failed", f"{e}\nDoes main call stagehand.serve when "
                                           "stagehand.requested() is true?") from None
        if hello.get("protocol") != PROTOCOL:
            self.kill()
            raise Problem("launch_failed", f"the app speaks protocol {hello.get('protocol')}, "
                                           f"this client speaks {PROTOCOL}")

    def _read_stdout(self):
        for raw in self.proc.stdout:
            self.lines.put(raw)
        self.lines.put(None)

    def _read_stderr(self):
        for raw in self.proc.stderr:
            self.stderr.append(raw.decode("utf-8", "replace").rstrip("\n"))

    def _next(self, wanted, doing):
        """The next protocol message `wanted` accepts. Other stdout lines are the app's own."""
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                raw = self.lines.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty:
                self.kill()
                raise Problem("timeout", f"the app did not {doing} within {self.timeout:g}s; "
                                         "killed it") from None
            if raw is None:
                self.lines.put(None)
                raise self._exited()
            try:
                message = json.loads(raw)
            except ValueError:
                message = None
            if isinstance(message, dict) and wanted(message):
                return message
            self.stderr.append(raw.decode("utf-8", "replace").rstrip("\n"))

    def _exited(self):
        try:
            status = self.proc.wait(1)
        except subprocess.TimeoutExpired:
            self.kill()
            return Problem("app_exited", "the app closed its stdout; killed it")
        self.readers[1].join(1)
        how = f"was killed by {signal.Signals(-status).name}" if status < 0 else f"exited with status {status}"
        tail = "".join(f"\n  | {line}" for line in self.stderr)
        return Problem("app_exited", f"the app {how}{tail}")

    def request(self, req):
        """Sends one request and returns the reply. Raises Problem if the app is gone or stuck."""
        self.seq += 1
        line = json.dumps({**req, "seq": self.seq}, ensure_ascii=False) + "\n"
        try:
            self.proc.stdin.write(line.encode())
            self.proc.stdin.flush()
        except (BrokenPipeError, ValueError):
            raise self._exited() from None
        reply = self._next(lambda m: m.get("seq") == self.seq and "ok" in m, f"answer {req.get('op')}")
        del reply["seq"]
        return reply

    def stop(self):
        """Asks the app to leave. A non-zero status is a failure even if every step passed."""
        self.request({"op": "quit"})
        try:
            status = self.proc.wait(self.timeout)
        except subprocess.TimeoutExpired:
            self.kill()
            raise Problem("timeout", "the app did not exit after quit; killed it") from None
        if status != 0:
            raise self._exited()

    def kill(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait()


# --- sessions --------------------------------------------------------------------------------


def session_dir():
    chosen = os.environ.get("STAGEHAND_DIR")
    if not chosen:
        runtime = os.environ.get("XDG_RUNTIME_DIR")
        chosen = (os.path.join(runtime, "stagehand") if runtime
                  else os.path.join(tempfile.gettempdir(), f"stagehand-{os.getuid()}"))
    os.makedirs(chosen, mode=0o700, exist_ok=True)
    if os.stat(chosen).st_uid != os.getuid():
        raise Problem("launch_failed", f"{chosen} belongs to another user")
    return chosen


def session_path(name, suffix):
    if not name or not all(c.isalnum() or c in "-_." for c in name) or name.startswith("."):
        raise Problem("bad_request", f"bad session name: {name!r}")
    return os.path.join(session_dir(), name + suffix)


def write_scenario(path, steps):
    text = json.dumps({"stagehand": SCENARIO_VERSION, "steps": steps}, indent=2, ensure_ascii=False)
    fd, temp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".stagehand-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        os.chmod(temp, 0o644)
        os.replace(temp, path)
    except BaseException:
        os.unlink(temp)
        raise


def broker(args):
    """Runs detached. Reports the launch on stdout, then serves the socket until `quit`."""
    def report(message):
        print(json.dumps(message), flush=True)

    sock_path = session_path(args.session, ".sock")
    lock = open(session_path(args.session, ".lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        report(Problem("launch_failed", f"session {args.session!r} is already running").reply())
        return EXIT_APP
    # Holding the lock means any socket left here is from a broker that died.
    if os.path.lexists(sock_path):
        os.unlink(sock_path)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(EXIT_APP))
    app = None
    try:
        steps = []
        if args.record:
            write_scenario(args.record, steps)
        app = App([args.app, *args.arg], args.timeout)
        server = socket.socket(socket.AF_UNIX)
        server.bind(sock_path)
        server.listen()
        report({"ok": True})
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
        serve_socket(server, app, args.record, steps)
        return 0
    except Problem as e:
        report(e.reply())
        return EXIT_APP
    except OSError as e:
        report(Problem("launch_failed", str(e)).reply())
        return EXIT_APP
    finally:
        if app:
            app.kill()
        if os.path.lexists(sock_path):
            os.unlink(sock_path)


def serve_socket(server, app, record, steps):
    while True:
        conn, _ = server.accept()
        with conn, conn.makefile("rwb") as f:
            conn.settimeout(app.timeout)
            try:
                for line in f:
                    reply, done = answer(line, app, record, steps)
                    f.write(json.dumps(reply, ensure_ascii=False).encode() + b"\n")
                    f.flush()
                    if done:
                        return
            except OSError:
                pass  # The client went away; the app is still fine.


def answer(line, app, record, steps):
    try:
        req = json.loads(line)
        if not isinstance(req, dict):
            raise ValueError
    except ValueError:
        return Problem("bad_request", "a request is one JSON object per line").reply(), False
    try:
        if req.get("op") == "quit":
            app.stop()
            return {"ok": True}, True
        reply = app.request(req)
    except Problem as e:
        return e.reply(), True
    if record and reply["ok"] and req.get("op") in RECORDED_OPS:
        steps.append(req)
        write_scenario(record, steps)
    return reply, False


def launch(args):
    record = os.path.abspath(args.record) if args.record else None
    if record and os.path.exists(record):
        raise Problem("bad_request", f"{args.record} already exists; not recording over it")
    session_path(args.session, "")
    argv = [sys.executable, os.path.abspath(__file__), "_broker", "--session", args.session,
            f"--timeout={args.timeout}", *(f"--arg={a}" for a in args.arg)]
    if record:
        argv.append(f"--record={record}")
    # The broker outlives us, so it must not hold our stderr: a caller reading it would never see the end.
    with open(session_path(args.session, ".log"), "w") as log:
        child = subprocess.Popen([*argv, "--", args.app], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=log, start_new_session=True)
    line = child.stdout.readline()
    child.stdout.close()
    if not line:
        raise Problem("launch_failed", "the session broker died before the app was ready; see "
                                       + session_path(args.session, ".log"))
    reply = json.loads(line)
    if not reply["ok"]:
        raise Problem(reply["error"]["code"], reply["error"]["message"])
    return reply


def ask_session(name, req):
    sock = socket.socket(socket.AF_UNIX)
    try:
        sock.connect(session_path(name, ".sock"))
    except (FileNotFoundError, ConnectionRefusedError):
        raise Problem("no_session", f"no session {name!r}; start one with: stagehand launch APP") from None
    with sock, sock.makefile("rwb") as f:
        f.write(json.dumps(req, ensure_ascii=False).encode() + b"\n")
        f.flush()
        line = f.readline()
    if not line:
        raise Problem("no_session", f"session {name!r} ended without answering")
    return json.loads(line)


# --- scenarios -------------------------------------------------------------------------------


def load_scenario(path):
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except OSError as e:
        raise Problem("bad_request", f"cannot read {path}: {e.strerror}") from None
    except ValueError as e:
        raise Problem("bad_request", f"{path} is not JSON: {e}") from None
    if not isinstance(doc, dict) or doc.get("stagehand") != SCENARIO_VERSION:
        raise Problem("bad_request", f'{path}: expected an object with "stagehand": {SCENARIO_VERSION}')
    unknown = sorted(set(doc) - {"stagehand", "steps"})
    if unknown:
        raise Problem("bad_request", f"{path}: unknown key {unknown[0]!r}")
    steps = doc.get("steps")
    if not isinstance(steps, list) or not steps:
        raise Problem("bad_request", f"{path}: steps must be a non-empty list")
    for n, step in enumerate(steps, 1):
        if not isinstance(step, dict) or step.get("op") not in STEP_OPS:
            raise Problem("bad_request", f"{path}: step {n} needs an op: {', '.join(STEP_OPS)}")
        if "seq" in step:
            raise Problem("bad_request", f"{path}: step {n} must not set seq")
    return steps


def run(args):
    steps = load_scenario(args.scenario)
    results = []
    failure = None

    def note(req, reply):
        results.append({"step": len(results) + 1, "request": req, **reply})
        if not args.json:
            print(f"{'ok  ' if reply['ok'] else 'FAIL'} {len(results):>3}  {show_request(req)}")
            if not reply["ok"]:
                print(indent(show_error(reply["error"]), "          "))
        return reply["ok"]

    app = None
    try:
        app = App([args.app, *args.arg], args.timeout)
        for step in steps:
            reply = app.request(step)
            if not note(step, reply):
                failure = reply["error"]
                break
        # After a failed step, how the app leaves is not news.
        if failure is None:
            app.stop()
    except Problem as e:
        failure = e.reply()["error"]
        if app and len(results) < len(steps):
            note(steps[len(results)], e.reply())
        elif not args.json:
            print(show_error(failure))
    finally:
        if app:
            app.kill()
    passed = sum(r["ok"] for r in results)
    if args.json:
        summary = {"ok": failure is None, "scenario": args.scenario, "passed": passed,
                   "total": len(steps), "steps": results}
        if failure:
            summary["error"] = failure
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(f"{'passed' if failure is None else 'failed'}: {passed} of {len(steps)} steps, {args.scenario}")
    return exit_code(failure)


# --- output ----------------------------------------------------------------------------------


def exit_code(error):
    return 0 if error is None else EXIT_BY_CODE.get(error["code"], EXIT_FAILED)


def indent(text, by):
    return "\n".join(by + line for line in text.split("\n"))


def quoted(text):
    return json.dumps(text, ensure_ascii=False)


def show_request(req):
    parts = [str(req.get("op"))]
    for key, value in req.items():
        if key not in ("op", "seq"):
            parts.append(f"{key}={json.dumps(value, ensure_ascii=False)}")
    return " ".join(parts)


def show_node(node, ids=False):
    parts = [node["role"]]
    if node["name"]:
        parts.append(quoted(node["name"]))
    if "value" in node:
        parts.append(f"value={quoted(node['value'])}")
    if "checked" in node:
        parts.append("checked" if node["checked"] else "unchecked")
    parts += [s for s in ("selected", "expanded", "disabled", "read_only", "focused") if node.get(s)]
    if "pos" in node:
        parts.append(f"{node['pos']} of {node['of']}")
    if "near" in node:
        parts.append(f"(near {quoted(node['near'])})")
    if ids:
        parts.append(f"#{node['id']}")
    return " ".join(parts)


def show_tree(nodes, ids, depth=0):
    for node in nodes:
        print("  " * depth + show_node(node, ids))
        show_tree(node.get("children", []), ids, depth + 1)


def show_error(error):
    lines = [f"{error['code']}: {error['message']}"]
    candidates = error.get("candidates", [])
    if candidates:
        lines.append({"ambiguous": "candidates:", "no_match": "nearest:",
                      "expect_failed": "on screen:"}.get(error["code"], "node:"))
        for i, node in enumerate(candidates):
            lines.append(f"  [{i}] {show_node(node, ids=True)}" if error["code"] == "ambiguous"
                         else f"  {show_node(node, ids=True)}")
    return "\n".join(lines)


# --- arguments -------------------------------------------------------------------------------


def positive(text):
    value = float(text)
    if not 0 < value < float("inf"):
        raise argparse.ArgumentTypeError("must be a positive number of seconds")
    return value


def natural(text):
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must not be negative")
    return value


def build_parser():
    parser = argparse.ArgumentParser(
        prog="stagehand", description="Drive a Blood pkg/ui app without a display.",
        epilog="exit status: 0 ok, 1 a step failed, 2 bad usage, 3 the app or session is gone")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    app = argparse.ArgumentParser(add_help=False)
    app.add_argument("app", metavar="APP", help="a program built with the stagehand harness")
    app.add_argument("--arg", action="append", default=[], metavar="VALUE",
                     help="pass VALUE to the app; repeat for more (use --arg=--flag for flags)")
    app.add_argument("--timeout", type=positive, default=10.0, metavar="SECONDS",
                     help="how long the app may take to start or answer (default 10)")

    session = argparse.ArgumentParser(add_help=False)
    session.add_argument("--session", "-s", default="default", metavar="NAME")
    session.add_argument("--json", action="store_true", help="print the reply as JSON")

    selector = argparse.ArgumentParser(add_help=False)
    group = selector.add_argument_group("selector", "all given parts must match")
    group.add_argument("--role", help="button, text_field, switch, text, ...")
    group.add_argument("--name", help="the whole accessible name")
    group.add_argument("--name-contains", metavar="TEXT")
    group.add_argument("--path", help="view keys, such as root/buttons/add; #2 is an indexed row")
    group.add_argument("--id", help="an id printed by tree --ids")
    group.add_argument("--index", type=natural, metavar="N", help="take the Nth match, from 0")

    p = commands.add_parser("run", parents=[app], help="start an app, replay a scenario, stop it")
    p.add_argument("scenario", metavar="SCENARIO.json")
    p.add_argument("--json", action="store_true", help="print one JSON report")

    p = commands.add_parser("launch", parents=[app, session], help="start an app and keep it for later commands")
    p.add_argument("--record", metavar="FILE", help="save each command that succeeds as a scenario")

    p = commands.add_parser("tree", parents=[session], help="print the accessibility tree")
    p.add_argument("--ids", action="store_true", help="show node ids")

    commands.add_parser("click", parents=[session, selector], help="activate a control, or focus a text field")
    p = commands.add_parser("type", parents=[session, selector], help="type into a text field")
    p.add_argument("text", metavar="TEXT")
    p.add_argument("--clear", action="store_true", default=None, help="replace what is there")
    p = commands.add_parser("key", parents=[session, selector], help="press a key, such as enter or cmd+a")
    p.add_argument("chord", metavar="CHORD")
    p = commands.add_parser("scroll", parents=[session, selector], help="turn the wheel over a node")
    p.add_argument("dy", type=float, metavar="DY", help="points; positive reveals what is below")

    p = commands.add_parser("expect", parents=[session, selector], help="check what is on screen")
    p.add_argument("--text", help="a node whose name or value is TEXT")
    p.add_argument("--text-contains", metavar="TEXT")
    p.add_argument("--count", type=natural, metavar="N", help="exactly N nodes match")
    p.add_argument("--absent", action="store_true", default=None, help="nothing matches")
    p.add_argument("--value", help="the one match has this value")
    for state in ("checked", "selected", "disabled", "focused"):
        p.add_argument(f"--{state}", action=argparse.BooleanOptionalAction, help=f"the one match is {state}")
    p.add_argument("--quit", action=argparse.BooleanOptionalAction, help="the app has asked to quit")

    p = commands.add_parser("advance", parents=[session], help="move the app's clock forward")
    p.add_argument("ms", type=natural, metavar="MS")
    commands.add_parser("stop", parents=[session], help="end the session")

    # Internal; not listed in help.
    p = commands.add_parser("_broker", parents=[app, session])
    p.add_argument("--record")
    return parser


def session_request(args):
    if args.command == "stop":
        return {"op": "quit"}
    keys = {
        "tree": (), "click": SELECTOR_KEYS, "type": ("text", "clear", *SELECTOR_KEYS),
        "key": ("chord", *SELECTOR_KEYS), "scroll": ("dy", *SELECTOR_KEYS), "advance": ("ms",),
        "expect": (*SELECTOR_KEYS, "text", "text_contains", "count", "absent", "value", "checked",
                   "selected", "disabled", "focused", "quit"),
    }[args.command]
    values = {key: getattr(args, key) for key in keys}
    return {"op": args.command, **{k: v for k, v in values.items() if v is not None}}


def main():
    try:
        return dispatch(build_parser().parse_args())
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
        return EXIT_FAILED
    except KeyboardInterrupt:
        return 130


def dispatch(args):
    try:
        if args.command == "_broker":
            return broker(args)
        if args.command == "run":
            return run(args)
        reply = launch(args) if args.command == "launch" else ask_session(args.session, session_request(args))
    except Problem as e:
        reply = e.reply()
    if getattr(args, "json", False):
        print(json.dumps(reply, ensure_ascii=False))
    elif not reply["ok"]:
        print(f"stagehand: {show_error(reply['error'])}", file=sys.stderr)
    elif args.command == "tree":
        show_tree(reply["tree"], args.ids)
    elif reply.get("app_quit") and args.command != "expect":
        print("the app has quit")
    return exit_code(reply.get("error"))


if __name__ == "__main__":
    sys.exit(main())
