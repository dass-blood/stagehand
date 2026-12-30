---
title: CLI reference
description: Every stagehand command, flag, default, output stream and exit status, for version 0.1.0.
---

```text
stagehand run APP SCENARIO.json        start, replay, stop
stagehand launch APP                   start and keep running
stagehand tree                         print the accessibility tree
stagehand click   SELECTOR             activate a control, or focus a text field
stagehand type    TEXT [SELECTOR]      type into a text field
stagehand key     CHORD [SELECTOR]     press a key
stagehand scroll  DY SELECTOR          turn the wheel over a node
stagehand expect  [SELECTOR] [CHECKS]  check what is on screen
stagehand advance MS                   move the app's clock
stagehand stop                         end the session
```

`run` stands alone. All the others work on a session that `launch` started. `stagehand --version` prints `0.1.0`. `--help` works on its own and after any command.

## Exit status

| Status | Meaning |
|---|---|
| 0 | success |
| 1 | a step failed: a selector did not resolve, a control could not be used, or a check did not hold |
| 2 | bad usage: an unknown flag, a malformed request or a broken scenario file |
| 3 | the app or session is gone: it did not start, crashed, timed out, broke the protocol or was never there |

## Output

Commands that act or check print nothing when they succeed. Errors go to stderr as `stagehand: CODE: MESSAGE`, often with a list of nodes. If an action makes the app quit, stdout says `the app has quit`.

With `--json`, the reply goes to stdout as one line, whether it succeeded or not. The exit status is the same.

```sh
stagehand click --role button --name Remove --json
```

```json title="Output, exit status 1"
{"ok":false,"error":{"code":"ambiguous","message":"2 nodes match role=\"button\" name=\"Remove\"; add path, id or index","candidates":[{"id":"9b808f6b33a1c654","role":"button","name":"Remove","near":"Buy milk"},{"id":"a5c3205ace506872","role":"button","name":"Remove","near":"Call the bank"}]}}
```

[Replies](../protocol/#replies) and [error codes](../protocol/#errors) are described with the protocol. Mistakes in the flags themselves are reported as text on stderr even with `--json`.

## Common options

These go with every command except `run`:

| Option | Default | Effect |
|---|---|---|
| `-s`, `--session NAME` | `default` | which session. Letters, digits, `-`, `_` and `.`, not starting with `.` |
| `--json` | off | print the reply as JSON |

These go with `run` and `launch`:

| Option | Default | Effect |
|---|---|---|
| `--arg VALUE` | none | pass `VALUE` to the app. Repeat it for more. Write `--arg=--flag` for a value that starts with `-` |
| `--timeout SECONDS` | `10` | how long the app may take to start, and to answer each request |

## Selector options

For `click`, `type`, `key`, `scroll` and `expect`. All parts you give have to hold. [Selectors](../../concepts/selectors/) explains how to choose.

| Option | Matches |
|---|---|
| `--role ROLE` | `group`, `grid`, `scroll_area`, `list`, `list_item`, `heading`, `text`, `button`, `text_field`, `switch`, `dialog`, `embed`, `radio_button` or `image` |
| `--name NAME` | the whole accessible name |
| `--name-contains TEXT` | part of the name |
| `--path PATH` | view keys joined by `/`. `#2` is the row with index 2 |
| `--id ID` | 16 lowercase hex digits, from `tree --ids`. Not together with `--path` |
| `--index N` | the Nth match of the other parts, from 0 |

## `run`

```text
stagehand run [--arg VALUE]... [--timeout SECONDS] [--json] APP SCENARIO.json
```

Starts `APP`, replays the [scenario](../scenarios/), sends `quit` and waits for the app to exit. It stops at the first step that fails. An app that refuses `quit`, or exits with a non-zero status after it, fails the run, even if every step passed.

`APP` is a file, or a program on `PATH` if no such file exists.

```sh
stagehand run ./counter examples/counter/scenario.json
```

```text title="Output"
ok     1  expect text="Clicked 0 times"
ok     2  click role="button" name="Add one"
ok     3  click role="button" name="Add one"
ok     4  expect text="Clicked 2 times"
ok     5  key chord="enter" role="button" name="Add one"
ok     6  expect text="Clicked 3 times"
ok     7  click role="button" name="Reset"
ok     8  expect text="Clicked 0 times"
passed: 8 of 8 steps, examples/counter/scenario.json
```

If step 4 asked for "Clicked 9 times" instead:

```text title="Output on stdout, exit status 1"
ok     1  expect text="Clicked 0 times"
ok     2  click role="button" name="Add one"
ok     3  click role="button" name="Add one"
FAIL   4  expect text="Clicked 9 times"
          expect_failed: no node matches text="Clicked 9 times"
          on screen:
            text "Clicked 2 times" #055b8d8d9d196184
failed: 3 of 8 steps, bad.json
```

Failures during a run are part of the transcript, so they are on stdout. A file that cannot be read or has the wrong shape is reported on stderr, before the app starts. `--json` prints [a report](../scenarios/#the-json-report) instead.

## `launch`

```text
stagehand launch [-s NAME] [--arg VALUE]... [--timeout SECONDS] [--record FILE] [--json] APP
```

Starts `APP` and returns once it is ready. The app keeps running in the background until `stop`.

`--record FILE` creates `FILE` once the app is ready, and saves each command that succeeds as a scenario step. `tree` and `stop` are not saved. If `FILE` exists, the command fails with status 2 and does not touch it. Two sessions cannot record to one file, and none can record over a session's own files. On Linux and macOS only you can read the recording; use `chmod` to share it.

A name that is in use gives status 3:

```text
stagehand: launch_failed: session 'default' is already running
```

## `tree`

```text
stagehand tree [--ids] [-s NAME] [--json]
```

Prints one line per node, with children indented: role, name, value, then states. `--ids` adds the id. `--json` always has the ids.

```text title="Part of tree --ids in the checklist"
group #763843c835a4e869
  switch "Water plants" checked #28ee4c52eee60d61
  button "Remove" #75591ed164a3a229
```

Works after the app has asked to quit.

## `click`

```text
stagehand click SELECTOR [-s NAME] [--json]
```

Activates the control, the way a screen reader does. A text field gets the focus instead. It does not press the mouse, so handlers for the pointer do not run.

## `type`

```text
stagehand type [--clear] [SELECTOR] [-s NAME] [--json] TEXT
```

Focuses the field, then inserts `TEXT` at the caret in one edit. Without a selector it types into whatever has focus. `--clear` replaces what is there, and `type --clear ""` empties the field.

```sh
stagehand type "Renew passport" --role text_field --name "New item"
```

## `key`

```text
stagehand key [SELECTOR] [-s NAME] [--json] CHORD
```

Focuses the control, if you give one, and presses the key.

A chord is any of `cmd`, `shift`, `opt` (or `alt`) and `ctrl`, then one key, joined by `+`. The key is a single character or one of `tab`, `enter`, `escape` (or `esc`), `backspace`, `space`, `insert`, `delete`, `home`, `end`, `pageup`, `pagedown`, `left`, `right`, `up`, `down`, `plus`, and `f1` to `f12`.

`cmd` is the primary modifier of `pkg/ui`. On a Linux or Windows keyboard that is Ctrl.

```sh
stagehand key enter --role button --name "Add one"
stagehand key cmd+a
```

The command succeeds even if nothing used the key. With `--json`, `handled` says whether something did.

## `scroll`

```text
stagehand scroll SELECTOR [-s NAME] [--json] DY
```

Turns the wheel over the middle of the node by `DY` points. A positive number reveals what is below.

```sh
stagehand scroll 200 --path root/rows
stagehand scroll --path root/rows -- -200
```

Any node on screen will do. It does not have to be a control.

## `expect`

```text
stagehand expect [SELECTOR] [CHECKS] [-s NAME] [--json]
```

Checks what is on screen and changes nothing. With only a selector it passes when at least one node matches.

| Check | Passes when |
|---|---|
| `--text TEXT` | a node's name or value is `TEXT` |
| `--text-contains TEXT` | a node's name or value contains `TEXT` |
| `--count N` | exactly `N` nodes match |
| `--absent` | no node matches |
| `--value VALUE` | exactly one node matches and has this value |
| `--checked`, `--no-checked` | exactly one node matches and is, or is not, checked |
| `--selected`, `--no-selected` | the same for selected |
| `--disabled`, `--no-disabled` | the same for disabled |
| `--focused`, `--no-focused` | the same for the focus |
| `--quit`, `--no-quit` | the app has, or has not, asked to quit. Needs no selector |

`--text` and `--text-contains` narrow the match like a selector. `--count`, `--absent` and the state checks exclude each other. Several state checks can go together.

A button has no value and cannot be checked, so `--value ""` and `--no-checked` fail on one.

```sh
stagehand expect --role switch --count 3
stagehand expect --role switch --name "Water plants" --checked
stagehand expect --role text_field --name "New item" --value ""
```

## `advance`

```text
stagehand advance [-s NAME] [--json] MS
```

Moves the app's clock forward and fires the timers on the way, in order. `MS` is at most 86400000, one day. See [virtual time](../../concepts/time/).

## `stop`

```text
stagehand stop [-s NAME] [--json]
```

Asks the app to quit, waits for it to exit and ends the session.

## Session files

Sessions live in the first of these directories that applies:

| System | Directory |
|---|---|
| any | `$STAGEHAND_DIR` |
| Linux, macOS | `$XDG_RUNTIME_DIR/stagehand` |
| Linux, macOS | `stagehand-UID` in the system's temporary directory. For root, `/var/run/stagehand` |
| Windows | `%LOCALAPPDATA%\stagehand` |

On Linux and macOS the directory has to belong to you and be closed to everyone else, mode 700. stagehand creates it that way, and refuses one that is not, or that is a symbolic link.

| File | Holds |
|---|---|
| `NAME.sock` | the Unix socket |
| `NAME.port` | the port and token, where sessions use TCP |
| `NAME.lock` | a lock that is held while the session runs |
| `NAME.log` | what went wrong in the background process. Emptied when a session starts |

## Environment

| Variable | Read by | Effect |
|---|---|---|
| `STAGEHAND_DIR` | client | where session files go |
| `STAGEHAND_TCP=1` | client | use a TCP port on Linux and macOS too. Meant for testing |
| `STAGEHAND=1` | app | serve the protocol. The client sets it |
