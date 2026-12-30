---
name: stagehand
description: Drive and test a Blood pkg/ui app headless through its accessibility tree, with no window, display or GPU. Not Browserbase's Stagehand. Use when writing or running UI tests for a Blood app, checking what a screen shows after a click or key press, or recording a scenario for CI.
---

# stagehand

Drives a Blood `pkg/ui` app from another process through its accessibility tree, with no window, GPU or display server. Consists of a Blood harness library (`dass-blood/stagehand`) and the `stagehand` CLI. Tested with Blood 0.0.25 on Linux (x86_64, arm64), macOS (arm64) and Windows (x86_64).

## Install

The current release is v0.1.0.

```sh
brew install dass-blood/tap/stagehand                                    # Linux and macOS
```

```powershell
scoop bucket add dass-blood https://github.com/dass-blood/scoop-bucket   # Windows
scoop install stagehand
```

Archives with a `SHA256SUMS.txt` are at `https://github.com/dass-blood/stagehand/releases/tag/v0.1.0`. To build from source with Blood 0.0.25:

```sh
git clone --branch v0.1.0 https://github.com/dass-blood/stagehand
cd stagehand
blood pkg fetch
blood build stagehand.cli.main -o stagehand
```

On Windows, build with `-o stagehand.exe`.

## Wire up a Blood `pkg/ui` app

Add `stagehand` next to `ui` in `package.blood` (if the app's `Package` declares `caps:`, include `.Env` and `.Stdio` there too; `ui.app.run` apps also need the `ui.app` dependency):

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

`blood pkg add github:dass-blood/stagehand --tag v0.1.0 --caps Env,Stdio` writes the `stagehand` entry for you. The package is listed at `https://blood.supply/registry/#/dass-blood/stagehand`.

Then lock and build:

```sh
blood pkg lock
blood build app.main -o my_app
```

Branch in `main` (use `stagehand.serve_app` instead of `stagehand.serve` for `ui.app.run`, whose `on` takes `mut cmds`):

```blood
pub fn main() -> u8 {
    provide { std.sys.Host } {
        if stagehand.requested() { return stagehand.serve(320.0, 160.0, State {}, draw, on) }
    }
    provide { ui.WindowHost } { ui.run("App", 320.0, 160.0, State {}, draw, on) }
}
```

Stdout carries the wire protocol while `STAGEHAND=1`, so the app must log to stderr.

## Record, then replay

Verified sequence against the shipped `checklist` example (`stagehand <cmd> --help` lists all flags):

```sh
stagehand launch ./checklist --record scenario.json   # file must not exist yet
stagehand tree --ids
stagehand click --path root/items/item-2/remove
stagehand type "Renew passport" --clear --role text_field
stagehand click --role button --name Add
stagehand advance 1000
stagehand expect --role switch --name "Renew passport"
stagehand expect --role button --name Remove --count 3
stagehand expect --text Saved
stagehand stop
```

Replay in CI against a fresh process (stops on the first failure):

```sh
stagehand run ./checklist scenario.json --json
```

Flag scopes: `--arg VALUE` (use `--arg=--flag` for flags) and `--timeout SECONDS` (default 10) apply to `launch` and `run`. `-s NAME` selects a session on `launch` and session commands (not `run`). Set `STAGEHAND_DIR` to isolate session files (let `stagehand` create it; an existing one must be yours, mode 700 and not a symbolic link), or `STAGEHAND_TCP=1` to use loopback TCP on Unix.

## Selectors, checks and traps

- `tree --ids` prints roles, names, values, states and 16-hex-digit ids, not paths. Build `--path` from the view keys in `draw`, starting at the root (for example `v.col("root")` > `v.row("item-${id}")` > `v.button("remove")` gives `root/item-2/remove`).
- All provided selector parts (`--role`, `--name`, `--name-contains`, `--path`, `--id`, `--index`) are ANDed; `--id` takes the digits without the `#` that `tree --ids` prints, and cannot be combined with `--path`. Action commands and state `expect` checks require exactly one match. Plain `expect` passes on one or more matches; `--count N` and `--absent` check cardinality.
- Prefer `--role` + `--name` or identity-key `--path` in saved scenarios; `#N` row indexes shift when items reorder, and ids are opaque.
- `--value` and `--checked`/`--no-checked` fail on a node that has no such state, such as a button.
- Follow every action with `expect`: `key` returns `ok: true` with `handled: false` (exit `0`) when nothing handles the key.
- `expect` takes flags, not a positional string: write `stagehand expect --text Saved`, not `stagehand expect Saved`.
- `scroll DY` requires a selector, for example `stagehand scroll 300 --role scroll_area` (positive reveals content below).
- Always run `stagehand stop` when finished (even after failures), and stop then relaunch after rebuilding the app binary, or a second `launch` fails with `already running` and commands keep driving the old binary.
- Exit codes: `0` ok, `1` step or assertion failed (including `record_failed`, where the app already ran the step so do not blindly retry), `2` bad usage or invalid scenario, `3` app crashed, hung, sent a malformed reply (`protocol_error`), refused `quit` or exited non-zero after it, or no session.

## Scenario JSON

`stagehand` must be `1` and `steps` must be non-empty. Allowed ops: `click`, `type`, `key`, `scroll`, `expect`, `advance`, `tree` (no `seq` or `quit`; unknown, repeated and `null` fields are errors; keys use `snake_case`):

```json
{
  "stagehand": 1,
  "steps": [
    { "op": "type", "role": "text_field", "name": "New item", "text": "Renew passport", "clear": true },
    { "op": "click", "role": "button", "name": "Add" },
    { "op": "key", "chord": "enter" },
    { "op": "scroll", "dy": 200, "role": "scroll_area" },
    { "op": "advance", "ms": 1000 },
    { "op": "expect", "name_contains": "Renew passport" }
  ]
}
```

Recording saves only succeeding action/check steps (not `tree`, `stop` or failed steps). A freshly launched `--record` file is empty and invalid to replay until at least one step succeeds.

## Limits

- It does not attach to a running app or a real window. The app has to be built with the library.
- Virtual clock only: `cmds.after(...)` fires via `stagehand advance MS` (0 to 86,400,000 ms per call), never wall-clock sleeps. Animations finish immediately.
- It does not test pixels, layout or real fonts, and `click` triggers accessible activation rather than pointer coordinates (no hover, drag or raw `v.on_input` pointer handlers).
- `type` works on single-line text fields only (not `v.editor`). Unrealized `v.list` rows are absent; hidden `v.scroll` rows need `scroll` before clicking.
- Single window only (`ui.app.Runner` is unsupported), and state changed outside `on` (such as background I/O) does not appear.
- JSON replies nested more than 256 levels (about 128 nodes deep) fail to parse and time out.
- On Windows arm64 under Blood 0.0.25 only the CLI builds (`pkg/ui` apps do not compile there yet). On Linux, binaries built with Wayland/X11/font dev packages installed still link those shared libraries at runtime.
