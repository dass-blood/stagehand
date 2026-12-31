![stagehand: replay UI tests without windows](assets/banner.png)

[![CI](https://github.com/dass-blood/stagehand/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/dass-blood/stagehand/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-dass--blood.github.io-7c5cbf)](https://dass-blood.github.io/stagehand/)
[![Latest release](https://img.shields.io/github/v/release/dass-blood/stagehand?display_name=tag)](https://github.com/dass-blood/stagehand/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Blood 0.0.25](https://img.shields.io/badge/blood-0.0.25-b3202a)](https://github.com/anomalyco/blood/releases/tag/v0.0.25)
[![BloodPkg](https://bloodpkg.org/badge/dass-blood/stagehand.svg)](https://bloodpkg.org/pkg/dass-blood/stagehand/)

# <img src="assets/icon.png" width="36" height="36" align="absmiddle" alt=""> stagehand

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

Read the [documentation](https://dass-blood.github.io/stagehand/), or the [protocol reference](docs/protocol.md) if you are writing your own client. To work on stagehand itself, start with [CONTRIBUTING.md](CONTRIBUTING.md).

## Status

v0.1, built against Blood 0.0.25. Blood is pre-alpha and `pkg/ui` changes between releases. The library reads `ui.Scene` and its accessibility tree directly, so expect to need a matching stagehand version when you upgrade Blood.

Where it stands on each system:

| System | State |
|---|---|
| Linux x86-64 and arm64, macOS arm64, Windows x86-64 | CI runs the full test suite natively |
| macOS x86-64, Windows arm64 | cross-compiled only; CI checks that they link, and no tests run on them |

Blood itself calls both Windows targets experimental, and does not test macOS x86-64 or Windows arm64 beyond compiling for them. Treat those last two as untested. On Windows arm64 only the client builds: Blood 0.0.25 cannot compile `pkg/ui` for it, so there is no app to drive natively yet.

If the Wayland, X11 and font development packages are installed when you build on Linux, `pkg/ui` links them, and the binary then needs those shared libraries wherever it runs, headless or not.

## Install

On Linux and macOS:

```sh
brew install dass-blood/tap/stagehand
```

On Windows:

```powershell
scoop bucket add dass-blood https://github.com/dass-blood/scoop-bucket
scoop install stagehand
```

Or take an archive for your system from the [v0.1.0 release](https://github.com/dass-blood/stagehand/releases/tag/v0.1.0) and check it against `SHA256SUMS.txt`. The programs are not signed or notarized, so macOS and Windows may warn about a downloaded copy. The Linux x86-64 one needs glibc 2.34 or newer.

The client is written in Blood too. To build it yourself you need Blood 0.0.25 and Clang 16 or newer:

```sh
git clone --branch v0.1.0 https://github.com/dass-blood/stagehand
cd stagehand
blood pkg fetch
blood build stagehand.cli.main -o stagehand
mkdir -p ~/.local/bin
cp stagehand ~/.local/bin/
```

On Windows, build with `-o stagehand.exe` and put that on your `PATH`. Blood needs the Visual Studio C++ build tools there.

The client lives in its own package under `cli/` and uses only Blood's `std`, with no C code. Apps that depend on the library do not pull it in.

Sessions use a Unix socket on Linux and macOS, in a directory that has to be yours and closed to everyone else (mode 700). If you set `STAGEHAND_DIR`, let stagehand create it. Blood's `std` has none on Windows, so there the client uses a loopback TCP port, guarded by a random token in a file under your `%LOCALAPPDATA%`. A tool that runs `stagehand launch` inside a job object that kills its processes on close will end the session along with the command.

For a coding agent, `npx skills add dass-blood/stagehand` installs [`skills/stagehand/SKILL.md`](skills/stagehand/SKILL.md), a one-page reference for wiring an app, the selectors and the limits.

## Wire up an app

Add the library to `package.blood`, next to `ui`:

```blood
deps: [
    Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] },
    Dep {
        name: "stagehand"
        source: .Git { url: "https://github.com/dass-blood/stagehand.git", tag: "v0.1.0" }
        caps: [.Env, .Stdio]
    },
]
```

Or run `blood pkg add github:dass-blood/stagehand --tag v0.1.0 --caps Env,Stdio`, which writes the same thing. The library is [listed on blood.supply](https://blood.supply/registry/#/dass-blood/stagehand) too. `package.lock` pins the commit. Then branch in `main`, passing the same size, state and callbacks to both:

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
stagehand expect  [SELECTOR] [CHECKS]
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
| `--value V`, `--checked`, `--selected`, `--disabled`, `--focused` | exactly one node matches and is in that state (`--no-checked` and so on for the opposite). Fails on a node that has no value or cannot be checked |
| `--quit` | the app has asked to quit |

Exit status is 0 for success, 1 for a failed step, 2 for bad usage, and 3 if the app crashed, hung, broke the protocol or isn't running. An app gets 10 seconds to start and to answer each request; `--timeout SECONDS` on `run` and `launch` changes that.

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

To record one, use `stagehand launch ./counter --record scenario.json` and work through the session by hand. The file must not exist yet, and only you can read it. Commands that succeed are saved; failed ones and `tree` are not. Steps are protocol requests, described in [docs/protocol.md](docs/protocol.md).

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

That is short for this, which works on every system:

```sh
blood pkg fetch
blood run stagehand.e2e.main
```

The first line downloads the packages in `package.lock`, once. The second builds the client and both examples, runs the unit tests with `blood test`, drives the examples through the client, and checks the client against [`tests/fake_app`](tests/fake_app/fake_app.blood), a small program that crashes, hangs or answers nonsense on request. Add `-- --only TEXT` to run the end-to-end tests with `TEXT` in their name.

The tests are written in Blood like the rest of the repository. They need no Python or anything else beyond what Blood needs to build.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) covers the checks to run, how to change the protocol and how to add a control or selector. Report security problems as described in [SECURITY.md](SECURITY.md).

## License

MIT
