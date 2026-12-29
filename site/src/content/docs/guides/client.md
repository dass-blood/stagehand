---
title: Drive an app over JSON
description: Talk to an app without the command line client, over its stdin and stdout or through a running session's socket.
---

The protocol is one JSON object per line in each direction. Any language that can start a process can use it.

The examples need the counter. In a [stagehand checkout](../../installation/#build-the-client-from-source):

```sh
blood build counter.main -o counter
```

## Try it in the shell

Set `STAGEHAND=1`, and the app reads requests on stdin:

```sh
printf '%s\n' \
  '{"seq":1,"op":"click","role":"button","name":"Add one"}' \
  '{"seq":2,"op":"expect","text":"Clicked 1 times"}' \
  '{"seq":3,"op":"quit"}' |
  STAGEHAND=1 ./counter
```

```json title="Output"
{"event":"ready","protocol":1}
{"seq":1,"ok":true,"target":{"id":"81a4ce0877c5f37a","role":"button","name":"Add one"}}
{"seq":2,"ok":true,"matches":1}
{"seq":3,"ok":true}
```

## A small client

This Python program needs nothing beyond the standard library:

```python title="drive.py"
import json, os, subprocess

app = subprocess.Popen(
    ["./counter"],
    env={**os.environ, "STAGEHAND": "1"},
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
    bufsize=1,
)

def read():
    line = app.stdout.readline()
    if not line:
        raise SystemExit(f"app exited with status {app.wait()}")
    return json.loads(line)

def ask(op, **keys):
    app.stdin.write(json.dumps({"op": op, **keys}) + "\n")
    reply = read()
    if not reply["ok"]:
        raise SystemExit(f"{reply['error']['code']}: {reply['error']['message']}")
    return reply

ready = read()
assert ready == {"event": "ready", "protocol": 1}, ready
ask("click", role="button", name="Add one")
print(ask("expect", text="Clicked 1 times"))
ask("quit")
print("exit", app.wait())
```

```sh
python3 drive.py
```

```text title="Output"
{'seq': 0, 'ok': True, 'matches': 1}
exit 0
```

A client for daily use should do a little more:

- **Check `protocol` in the greeting** and refuse a number you do not know.
- **Skip lines that are not yours.** An app may print to stdout by mistake. Send a `seq` with each request and wait for the reply that repeats it.
- **Set a time limit.** An app stuck in a loop never replies. The `stagehand` client allows 10 seconds, then kills it.
- **Read stderr**, or send it to a file. An app that fills an unread pipe blocks.

## Join a running session

`stagehand launch` leaves a Unix socket on Linux and macOS. It takes the same requests, without the greeting. With [socat](http://www.dest-unreach.org/socat/):

```sh
export STAGEHAND_DIR="$PWD/sessions"
stagehand launch ./counter
echo '{"op":"click","path":"root/buttons/add"}' | socat - UNIX-CONNECT:"$STAGEHAND_DIR/default.sock"
stagehand expect --text "Clicked 1 times"
stagehand stop
```

```json title="Output of socat"
{"ok":true,"target":{"id":"81a4ce0877c5f37a","role":"button","name":"Add one"}}
```

`STAGEHAND_DIR` puts the socket somewhere you know. Without it, see [session files](../../reference/cli/#session-files). There is no `seq` in this reply because the session uses its own.

The socket serves one client at a time, so close the connection when you are done. A `quit` sent here also ends the session.

On Windows a session is a TCP port on `127.0.0.1`. `NAME.port` in the session directory holds the port and a token, which you send as the first line. The [protocol reference](../../reference/protocol/#sessions) has the details.

## Next

Every request, key and error code is in the [protocol reference](../../reference/protocol/).
