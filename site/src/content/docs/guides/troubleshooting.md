---
title: Troubleshooting
description: Find the message stagehand printed, see what caused it and fix it.
---

Every error starts with a code. Search this page for yours.

## `ambiguous`

```text
stagehand: ambiguous: 2 nodes match role="button" name="Remove"; add path, id or index
```

Several nodes fit, so none was used. Find the right one by its `near` hint, then add a `--path` for it. The path comes from the keys in the app's `draw` function. [Selectors](../../concepts/selectors/#reading-an-ambiguity-error) explains the candidate lines.

## `no_match`

```text
stagehand: no_match: no node matches role="button" name="Delete"
```

Compare your selector with the nodes listed under `nearest`. Common causes:

- The name differs in case or spacing. `--name` compares the whole name.
- A path is incomplete. It has to start at the root.
- The row is in a `v.list` that has not realized it. Scroll the list first.
- The item appears after a timer. Use `stagehand advance`.

`index 7 is out of range: 2 matched` means the other parts matched fewer nodes than you counted.

## `disabled`

```text
stagehand: disabled: button "Add" is disabled
```

Bring the app to a state where the control is enabled. In the checklist, "Add" needs text in the field first. To check that a control is disabled, use `stagehand expect --role button --name Add --disabled`.

## `unreachable`

The control exists but is scrolled out of view, or something covers it. Scroll the container that holds it, then try again:

```sh
stagehand scroll 200 --path root/rows
```

Use your own path. A negative number scrolls back up. If a dialog covers the control, close the dialog.

## `not_actionable`

```text
stagehand: not_actionable: heading "Checklist" takes no input
```

You selected text or a container. Click the control inside it.

## `not_editable`

`type` was aimed at something other than an editable single-line field, or nothing had focus and you gave no selector. Add `--role text_field --name NAME`. `v.editor` is [not supported](../../compatibility/limits/).

## `expect_failed`

```text
stagehand: expect_failed: no node matches text="3 of 3 done"
on screen:
  text "0 of 2 done" #119501a8c1c3e18c
  text "Saving" #9da9eb74780dcb9d
```

The check did not hold. `on screen` shows what was there. If the app shows an older state, look for a timer that has not fired. If it never changes, the state may be changing outside `on`, where stagehand cannot see it.

## `launch_failed`

```text
launch_failed: the app did not say it was ready within 10s; killed it
Does main call stagehand.serve when stagehand.requested() is true?
```

The program started but did not speak the protocol. Check the branch in [`main`](../instrument/#2-branch-in-main), and that it runs before anything opens a window. For an app that needs longer to load, use `--timeout 30`.

Other messages with this code:

| Message | Fix |
|---|---|
| `no such program: ./app` | check the path. A name without a slash is looked up here, then on `PATH` |
| `the app exited with status N` | run it by hand with `STAGEHAND=1` and read its output |
| `session 'default' is already running` | `stagehand stop`, or use another name with `-s` |
| `the app speaks protocol 2, this client speaks 1` | build the client and the app from the same stagehand commit |
| `... is open to other users` | make the session directory private with `chmod 700`, or set `STAGEHAND_DIR` |
| `... belongs to another user`, `... is a symbolic link` | set `STAGEHAND_DIR` to a directory of your own |

## `duplicate_id`

```text
stagehand: duplicate_id: 2 nodes have the id 9b808f6b33a1c654; give views under one parent different keys
```

Two views under the same parent were given the same key in `draw`. `pkg/ui` works ids out from keys, so it cannot tell them apart either. The two nodes are listed below the message.

## `protocol_error`

The app sent a reply that does not follow the [protocol](../../reference/protocol/#replies), or refused to quit. An app that uses the library never does. If yours does, something else in it is printing JSON with a `seq` to stdout.

## `app_exited`

```text
app_exited: the app exited with status 7
  | index out of range
```

The app ended during a request. The lines after `|` are the last it printed, 20 at most. In a session this also ends the session, so launch again.

If all steps passed and the run still fails with this code, the app returned a non-zero status after `quit`.

## `timeout`

```text
timeout: the app did not answer expect within 10s; killed it
```

The app was busy for longer than the limit, or is stuck. The limit is `--timeout` on `run` and `launch`. Look for a loop in `on` or `draw`, or a call that waits for something outside.

## `no_session`

```text
stagehand: no_session: no session 'default'; start one with: stagehand launch APP
```

Nothing is running under that name. If you launched it with `-s`, every later command needs the same `-s`. `STAGEHAND_DIR` has to be the same as well. An app that crashed has ended its session.

On Windows, a tool that starts `stagehand launch` inside a job object that kills its processes on close ends the session too. Use `stagehand run` there.

## `app_quit`

The app asked to quit and takes no more input. `tree` and `expect` still work, so you can check the last screen or `--quit`. Then use `stagehand stop`.

## `bad_request`

The command or a scenario step does not make sense, and the exit status is 2. The message says which key, role or combination it is. In a scenario, look for a misspelt key:

```text
FAIL   1  click nmae="Add one"
          bad_request: field `nmae`: expected a known field, found Token.Str at 1:15 (byte 14)
```

## `record_failed`

The step passed, but the scenario file could not be written. Check the directory and the free space. The app has already changed.

## The build fails

- **Packages are missing.** Run `blood pkg fetch`. For `needs blood pkg lock`, run that in your app.
- **`pkg/ui` does not compile for Windows arm64.** Blood 0.0.25 cannot build it. [Only the client](../../compatibility/platforms/) works there.
- **A shared library is missing when the app starts on another Linux machine.** `pkg/ui` links Wayland, X11 and font libraries if their development packages are installed when you build. Build without them, or install the libraries on the other machine.

## Still stuck

[Open an issue](https://github.com/dass-blood/stagehand/issues/new/choose) with the output of `stagehand --version` and `blood --version`, your system, and the smallest scenario that shows the problem.
