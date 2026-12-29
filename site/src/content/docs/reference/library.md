---
title: Library API
description: The public functions and types of the stagehand Blood package, with their signatures, capabilities and return values.
---

The library is the Blood package `stagehand`, version 0.1.0. An app needs `requested` and one of the two `serve` functions. `Stage` is there for tests in the same process.

## `stagehand.requested`

```rust
pub fn requested() -> bool needs { std.sys.Env }
```

True when the environment has `STAGEHAND=1`, which the client sets on programs it starts. Call it at the top of `main`.

## `stagehand.serve`

```rust
pub fn serve<S, Msg: std.Clone + std.Storable>(
    w: f32,
    h: f32,
    move state: S,
    draw: |S, mut ui.View<Msg>| -> () from { draw },
    on: |mut S, move Msg, move ui.Cmds<Msg>| -> ui.Cmds<Msg> from { on },
) -> u8 needs { std.sys.Stdio }
```

Runs `draw` and `on` without a window. Takes the callbacks of `ui.run`.

| Parameter | Meaning |
|---|---|
| `w`, `h` | size of the window in points. Pass what you pass to `ui.run` |
| `state` | the start state. It is moved in |
| `draw` | builds the view |
| `on` | handles a message and returns the commands |

It prints the greeting, then answers requests on stdin until `quit` or the end of input. It returns the exit status for `main`: 0, or 1 if stdin or stdout failed.

Stdout belongs to the protocol while this runs. Log to stderr.

## `stagehand.serve_app`

```rust
pub fn serve_app<S, Msg: std.Clone + std.Storable>(
    w: f32,
    h: f32,
    move state: S,
    draw: |S, mut ui.View<Msg>| -> () from { draw },
    on: |mut S, move Msg, mut ui.Cmds<Msg>| -> () from { on },
) -> u8 needs { std.sys.Stdio }
```

The same for apps that use `ui.app.run`, whose `on` borrows its commands and returns nothing.

## `stagehand.Stage`

```rust
pub struct Stage<Msg>
```

A running app with no window. Its fields are private. Your code keeps the state and passes it in each time, so a test can look at it between requests.

### `Stage.open`

```rust
pub fn Stage.open<S, Msg: std.Clone + std.Storable>(
    w: f32,
    h: f32,
    mut state: S,
    draw: |S, mut ui.View<Msg>| -> () from { draw },
    on: |mut S, move Msg, move ui.Cmds<Msg>| -> ui.Cmds<Msg> from { on },
) -> Stage<Msg>
```

Opens a scene of `w` by `h` points and runs frames until it settles. The virtual clock starts here.

### `Stage.handle`

```rust
pub fn Stage.handle<S, Msg: std.Clone + std.Storable>(
    mut st: Stage<Msg>, mut state: S, line: [u8],
    draw: |S, mut ui.View<Msg>| -> () from { draw },
    on: |mut S, move Msg, move ui.Cmds<Msg>| -> ui.Cmds<Msg> from { on },
) -> (str, bool)
```

Answers one request line. Returns the reply as JSON, without a newline, and whether the request was `quit`. A bad request gives a reply with `"ok":false`. It does not fail.

Pass the same `draw` and `on` as to `open`. [Test without a second process](../../guides/instrument/#test-without-a-second-process) has a complete test.

## Wire types

These are public so that Blood code can encode and decode the protocol with `std.json`:

| Name | What it is |
|---|---|
| `PROTOCOL` | the protocol version, `1` |
| `Request` | one variant for each `op`: `Tree`, `Click`, `Type`, `Key`, `Expect`, `Scroll`, `Advance`, `Quit` |
| `Reply` | a reply line |
| `NodeInfo` | a node in a reply |
| `Failure` | the `error` of a reply |

The [protocol reference](../protocol/) describes their keys.

## Keys

Chords are read by [src/keys.blood](https://github.com/dass-blood/stagehand/blob/main/src/keys.blood), which has no public functions. Send a `key` request instead. The names it accepts are listed under [`key`](../cli/#key).

A letter with `shift` reaches the app as the capital letter, because `pkg/ui` expects the character with Shift already applied. With `cmd` or `ctrl` held as well, the letter stays as you wrote it.

## Capabilities

The package declares `.Env` and `.Stdio`. `serve` and `serve_app` need `std.sys.Stdio`, and `requested` needs `std.sys.Env`. `provide { std.sys.Host }` in `main` supplies both. `Stage` needs neither. The library opens no file, port or socket.

## Source

[serve.blood](https://github.com/dass-blood/stagehand/blob/main/src/serve.blood) · [stage.blood](https://github.com/dass-blood/stagehand/blob/main/src/stage.blood) · [protocol.blood](https://github.com/dass-blood/stagehand/blob/main/src/protocol.blood)
