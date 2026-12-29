---
title: The headless harness
description: How the library runs a pkg/ui app without a window, from the environment variable to the reply line.
---

The library runs your real `draw` and `on` functions against a `ui.Scene` that has no window behind it. Your app's code does not know the difference.

## Starting up

The client starts your program with `STAGEHAND=1` in its environment. Your `main` checks that with `stagehand.requested()` and calls `serve` instead of opening a window. Started any other way, the app behaves as it always did.

`serve` then prints one line on stdout:

```json
{"event":"ready","protocol":1}
```

From here on stdout belongs to the protocol. Log to stderr. The client ignores stdout lines that are not protocol messages, and shows the last of them if the app dies.

## What takes the place of a window

| In a window | Headless |
|---|---|
| The system delivers mouse and key events | A request is turned into a `ui.Input`, such as `.Activate`, `.Focus`, `.Key` or `.Wheel` |
| The GPU draws each frame | `ui.FakeShell` accepts the frame and draws nothing |
| Text is measured with real fonts | `ui.OutlineText` supplies stand-in metrics |
| The clock follows the wall clock | The clock moves on [`advance`](../time/) |
| A screen reader reads the accessibility tree | stagehand reads the same tree |

Because the text metrics are stand-ins, lines may wrap in other places than they do in the window. That is one reason stagehand does not check layout.

## One request

`Stage.handle` in [src/stage.blood](https://github.com/dass-blood/stagehand/blob/main/src/stage.blood) carries each request out the same way:

1. **Decode.** A key it does not know is an error. A misspelt selector must not match more than you meant.
2. **Resolve.** The [selector](../selectors/) has to match exactly one node, except in `expect`.
3. **Check.** The node has to be an enabled control that can be reached.
4. **Act.** The input goes through `ui.Scene`, which calls your `on`.
5. **Settle.** Frames run until the scene asks for no more, 16 at most. Animations finish at once.
6. **Read.** The new accessibility tree replaces the old one. The reply goes out.

The next request therefore always sees the finished result. There is nothing to poll for.

## Sessions and single runs

`stagehand run` keeps the app as a direct child, replays one file and exits.

`stagehand launch` has to leave the app running for later commands. It starts a second copy of itself in the background to hold the app's stdin and stdout. That process listens on a Unix socket, or on a loopback TCP port on Windows, and passes requests on one at a time. `stagehand stop` ends both. `-s NAME` lets several sessions run side by side.

## `serve` or `serve_app`

`pkg/ui` has two ways to run an app, and the library has a match for each:

- `ui.run` takes an `on` that receives its commands and returns them. Use `stagehand.serve`.
- `ui.app.run` takes an `on` that borrows its commands. Use `stagehand.serve_app`.

[Instrumenting an app](../../guides/instrument/) shows both. The signatures are in the [library reference](../../reference/library/).
