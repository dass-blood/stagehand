---
title: Instrument a pkg/ui app
description: Add the library and one branch in main, then drive your own app from the shell or from blood test.
---

An app needs two changes: a dependency, and a branch in `main`. Your `draw` and `on` functions stay as they are.

This guide builds a small app from nothing, so you can copy it and run it. You need the [client](../../installation/), Blood 0.0.25 and Clang.

## 1. Add the dependency

In an empty directory called `lamp`, create `package.blood`:

```rust title="package.blood"
Package {
    name: "lamp"
    version: "0.1.0"
    entry: "lamp.main"
    caps: [.Env, .Stdio]
    deps: [
        Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] },
        Dep {
            name: "stagehand"
            source: .Git { url: "https://github.com/dass-blood/stagehand.git", tag: "v0.1.0" }
            caps: [.Env, .Stdio]
        },
    ]
}
```

`.Env` lets the library look for `STAGEHAND`, and `.Stdio` lets it speak the protocol. The package needs both capabilities itself to pass them on.

In a package that has `ui` already, this adds the same lines:

```sh
blood pkg add github:dass-blood/stagehand --tag v0.1.0 --caps Env,Stdio
```

## 2. Branch in `main`

```rust title="lamp.blood" {21-23}
namespace lamp

@derive(Copy, Eq) enum Msg { Toggle }
@derive(Copy) struct State { on: bool = false }

fn draw(s: State, mut v: ui.View<Msg>) {
    v.col("root", ui.Box { gap: 12.0 }) { mut v =>
        v.text("status", if s.on { "Lamp is on" } else { "Lamp is off" }, ui.StyleId.none())
        v.button("switch", "Switch", .Toggle)
    }
}

fn on(mut s: State, move msg: Msg, move cmds: ui.Cmds<Msg>) -> ui.Cmds<Msg> {
    match msg { .Toggle => s.on = !s.on }
    move cmds
}

pub fn main() -> u8 {
    // stagehand.requested() is true only when the client started this process.
    // Pass the same size, state and functions to both.
    provide { std.sys.Host } {
        if stagehand.requested() { return stagehand.serve(320.0, 160.0, State {}, draw, on) }
    }
    provide { ui.WindowHost } { ui.run("Lamp", 320.0, 160.0, State {}, draw, on) }
}
```

Started normally, the app opens its window as before.

## 3. Build and drive it

```sh
blood pkg lock
blood build lamp.main -o lamp
stagehand launch ./lamp
stagehand tree
stagehand click --role button --name Switch
stagehand expect --text "Lamp is on"
stagehand stop
```

```text title="Output of tree"
group
  text "Lamp is off"
  button "Switch"
```

## If your app uses `ui.app.run`

There `on` borrows its commands instead of returning them. Call `serve_app`, as the [checklist](https://github.com/dass-blood/stagehand/blob/main/examples/checklist/checklist.blood) does:

```rust title="From examples/checklist/checklist.blood"
pub fn main() -> u8 {
    provide { std.sys.Host } {
        if stagehand.requested() { return stagehand.serve_app(420.0, 360.0, initial(), draw, on) }
    }
    provide { ui.WindowHost } { ui.app.run("Checklist", 420.0, 360.0, initial(), draw, on) }
}
```

That package also depends on `ui.app`.

## Make controls easy to find

- **Give every control a name.** `v.button` and `v.field` take one. For your own controls use `v.describe`, so screen readers get it as well.
- **Key rows by what they hold.** `v.row("item-${it.id}", ..)` keeps its path when rows above it go away. A row number does not.
- **Show the state you want to check.** If saving leaves no trace on screen, neither a test nor a user can tell that it happened.
- **Log to stderr.** Stdout carries the protocol while serving.
- **Pass settings as arguments.** `stagehand launch ./lamp --arg=--seed --arg 7` starts the app with `--seed 7`.

## Test without a second process

The library also works inside `blood test`, with no client and nothing to start. Add this to `lamp.blood`:

```rust title="lamp.blood"
test "the switch turns the lamp on" {
    let state = State {}
    let stage = stagehand.Stage.open(320.0, 160.0, mut state, draw, on)
    let (_, _) = stage.handle(mut state, r#"{"op":"click","path":"root/switch"}"#, draw, on)
    let (reply, done) = stage.handle(mut state, r#"{"op":"expect","text":"Lamp is on"}"#, draw, on)
    assert reply == r#"{"seq":0,"ok":true,"matches":1}"#
    assert state.on
    assert !done
}
```

```sh
blood test
```

You can look at `state` directly here, which the client cannot. In return you write JSON by hand and get no transcript.

## Next

[Record a scenario and run it in CI](../ci/).
