# stagehand

Drive a Blood `pkg/ui` app from another process through its accessibility tree. It opens no window and needs no GPU or display server.

It has two parts:

- a Blood library that runs your app's `draw` and `on` headless and answers JSON requests on stdin and stdout
- a command line client, `stagehand`, that finds controls by role and name, acts on them, checks the result, and replays recorded scenarios

```console
$ stagehand launch ./checklist
$ stagehand click --role button --name Remove
stagehand: ambiguous: 3 nodes match role="button" name="Remove"; add path, id or index
candidates:
  [0] button "Remove" (near "Buy milk") #9b808f6b33a1c654
  [1] button "Remove" (near "Water plants") #75591ed164a3a229
  [2] button "Remove" (near "Call the bank") #a5c3205ace506872
$ stagehand click --path root/items/item-2/remove
$ stagehand expect --name "Water plants" --absent
$ stagehand stop
```

A selector has to match exactly one node. If it matches none or several, the command fails, nothing is clicked, and you get the candidates.

## Status

v0.1, built and tested against Blood 0.0.25 on Linux x86-64. Blood is pre-alpha and `pkg/ui` changes between releases. The library reads `ui.Scene` and its accessibility tree directly, so expect to need a matching stagehand version when you upgrade Blood.

If the Wayland, X11 and font development packages are installed when you build, `pkg/ui` links them, and the binary then needs those shared libraries wherever it runs, headless or not.

## Install

The client is written in Blood too. Build it with Blood 0.0.25 (which needs Clang 16 or newer) and put it on your `PATH`:

```sh
git clone https://github.com/dass-blood/stagehand
cd stagehand
blood build stagehand.cli.main -o stagehand
install -Dm755 stagehand ~/.local/bin/stagehand
```

It lives in its own package under `cli/` and uses only Blood's `std`, with no C code. Apps that depend on the library do not pull it in. I have only run it on Linux. Sessions use Unix sockets, so it will not work on Windows.

## Wire up an app

Add the library to `package.blood`, next to `ui`:

```blood
deps: [
    Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] },
    Dep {
        name: "stagehand"
        source: .Git { url: "https://github.com/dass-blood/stagehand.git", branch: "main" }
        caps: [.Env, .Stdio]
    },
]
```

`package.lock` pins the commit. Then branch in `main`, passing the same size, state and callbacks to both:

```blood
pub fn main() -> u8 {
    provide { std.sys.Host } {
        if stagehand.requested() { return stagehand.serve(320.0, 160.0, State {}, draw, on) }
    }
    provide { ui.WindowHost } { ui.run("Counter", 320.0, 160.0, State {}, draw, on) }
}
```

`requested()` is true only when the client started the process (it sets `STAGEHAND=1`). If you use `ui.app.run`, whose `on` takes `mut cmds`, call `stagehand.serve_app` instead. Stdout carries the protocol while serving, so log to stderr.

[`examples/counter`](examples/counter/counter.blood) and [`examples/checklist`](examples/checklist/checklist.blood) are complete apps, one for each form.

## Commands

```
stagehand run APP SCENARIO.json      start, replay, stop
stagehand launch APP [--record FILE] start and keep running
stagehand tree [--ids]
stagehand click   SELECTOR
stagehand type    TEXT [--clear] [SELECTOR]
stagehand key     CHORD [SELECTOR]   enter, shift+tab, cmd+a
stagehand scroll  DY SELECTOR
stagehand expect  SELECTOR [CHECKS]
stagehand advance MS
stagehand stop
```

`-s NAME` picks a session, so several apps can run at once. `--json` prints the raw reply. Without a selector, `type` and `key` go to whatever has focus.

Selector parts, all of which must hold: `--role`, `--name` (exact), `--name-contains`, `--path`, `--id`, `--index`. A path is the chain of view keys from your `draw` code: `v.col("root")` containing `v.button("add", ..)` is `root/add`, and `#2` is an indexed row. Paths and ids stay the same between runs.

`expect` passes if something matches. You can ask for more:

| Flag | Passes when |
|---|---|
| `--text T`, `--text-contains T` | a node's name or value is, or contains, `T` |
| `--count N` | exactly `N` nodes match |
| `--absent` | nothing matches |
| `--value V`, `--checked`, `--selected`, `--disabled`, `--focused` | exactly one node matches and is in that state (`--no-checked` and so on for the opposite) |
| `--quit` | the app has asked to quit |

Exit status is 0 for success, 1 for a failed step, 2 for bad usage, and 3 if the app crashed, hung or isn't running. An app gets 10 seconds to start and to answer each request; `--timeout SECONDS` on `run` and `launch` changes that.

## Scenarios

```json
{
  "stagehand": 1,
  "steps": [
    { "op": "click", "role": "button", "name": "Add one" },
    { "op": "expect", "text": "Clicked 1 times" }
  ]
}
```

`stagehand run ./counter scenario.json` starts a fresh process, stops at the first failure and exits non-zero. `--json` prints a report for CI.

To record one, use `stagehand launch ./counter --record scenario.json` and work through the session by hand. Commands that succeed are saved; failed ones and `tree` are not. Steps are protocol requests, described in [docs/protocol.md](docs/protocol.md).

## Time

The app's clock only moves when you say so. A message sent with `cmds.after(std.time.seconds(1), ..)` arrives after `stagehand advance 1000`, not after a second of waiting. Animations finish at once. There is nothing to poll for and no sleeps to tune.

## What it does not do

- It does not test pixels, layout or real fonts. Text is measured with `pkg/ui`'s stand-in metrics, so wrapping can differ from the real window.
- It does not attach to a running app or a real window. The app has to be built with the library.
- `click` activates a control the way a screen reader does. It does not press the mouse at a point, so hover, drag and `v.on_input` pointer handlers are not covered.
- `type` works on single-line fields, not on `v.editor`.
- Rows that `v.list` has not realized are not in the tree. Rows hidden inside a `v.scroll` are, but need a `scroll` before they can be clicked.
- One window only. There is no support for `ui.app.Runner`.
- State that changes outside `on`, such as background I/O, will not show up.

## Tests

With Blood 0.0.25 on `PATH`:

```sh
tests/run.sh
```

It builds the client, runs the Blood tests of both packages, compiles both examples and drives them through the client, and checks the client against apps that crash, hang or answer nonsense. The last two are Python 3 scripts that run the built binary, so the tests need Python even though stagehand does not.

## License

MIT
