---
title: Architecture
description: How the repository is laid out, which file does what, and the path of one request through the client and the library.
---

The repository is one Blood workspace. The library and the client are separate packages that share only the protocol.

| Path | What is there |
|---|---|
| [`src/`](https://github.com/dass-blood/stagehand/tree/main/src) | the library an app links: requests in, accessibility tree out |
| [`cli/`](https://github.com/dass-blood/stagehand/tree/main/cli) | the `stagehand` client. It uses only Blood's `std` |
| [`examples/`](https://github.com/dass-blood/stagehand/tree/main/examples) | `counter` uses `serve`, `checklist` uses `serve_app`. The tests drive both |
| [`tests/e2e/`](https://github.com/dass-blood/stagehand/tree/main/tests/e2e) | the end-to-end tests |
| [`tests/fake_app/`](https://github.com/dass-blood/stagehand/tree/main/tests/fake_app) | an app that crashes, hangs or answers nonsense on request |
| [`docs/protocol.md`](https://github.com/dass-blood/stagehand/blob/main/docs/protocol.md) | the protocol reference that ships in the archives |
| [`site/`](https://github.com/dass-blood/stagehand/tree/main/site) | this website |

## The library

| File | Role |
|---|---|
| `serve.blood` | `requested`, `serve`, `serve_app`: the loop over stdin and stdout |
| `stage.blood` | `Stage`: resolves selectors, sends input to `ui.Scene`, moves the clock, reads the tree |
| `protocol.blood` | the request, reply and node types |
| `keys.blood` | reads chords such as `shift+tab` |

## The client

| File | Role |
|---|---|
| `main.blood` | arguments, and the request each command sends |
| `session.blood` | `launch`, and the background process that holds a session |
| `endpoint.blood` | Unix sockets, and TCP with a token where there are none |
| `app.blood` | the app as a child process: greeting, requests, timeouts, exit |
| `scenario.blood` | reads, replays and writes scenarios |
| `show.blood` | prints nodes, errors and exit statuses |
| `json.blood` | small helpers for JSON values |

## The path of a click

`stagehand click --role button --name Add` in a running session:

1. `main.blood` turns the flags into `{"op":"click","role":"button","name":"Add"}`.
2. `session.blood` connects to the session and sends the line.
3. The background process receives it, adds a `seq` and passes it to the app's stdin.
4. In the app, `serve.blood` reads the line and calls `Stage.handle`.
5. `stage.blood` resolves the selector against the last tree, checks the control, sends `.Activate` to the scene, runs frames until it settles and reads the new tree.
6. The reply goes back the same way. If the session records and the step passed, the background process saves it.
7. `show.blood` prints an error, if there is one, and picks the exit status.

`stagehand run` skips steps 2 and 3. It holds the app itself.

## Decisions worth knowing

- **Unknown keys are errors.** A selector with a typo must fail, not match more than it should.
- **Actions need exactly one match.** The library never picks the first of several.
- **The client does not depend on the library.** That keeps `pkg/ui` and its C code out of it. The price is that the protocol version is written down twice.
- **The app opens no port.** Only the client's background process listens, and only the same user can reach it.
