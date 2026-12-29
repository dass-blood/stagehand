---
title: Virtual time and replay
description: Why the app's clock stands still, what advance does to timers, and what makes a scenario replay the same way every time.
---

The app's clock stands still until you move it. A timer set for one second fires after `stagehand advance 1000`, not after a second.

## Try it

The checklist marks itself "Saving" on every change and asks for a message one second later:

```rust title="From examples/checklist/checklist.blood"
s.rev += 1
s.saved = false
cmds.after(std.time.seconds(1), .Saved { rev: s.rev })
```

In a session with that app:

```sh
stagehand click --role button --name "Clear done"
stagehand expect --text Saving
stagehand advance 1000
stagehand expect --text Saved
```

You can wait an hour before the third command and "Saving" will still be there. That makes the state in between testable.

## What `advance` does

It moves the clock forward by the milliseconds you give. On the way it stops at each timer that is due, delivers the message and runs frames until the app settles. A timer set by another timer fires in the same command if it falls inside the span.

- The clock moves only forward. The most you can give at once is 86,400,000 ms, which is 24 hours.
- Nothing else moves it. Clicking, typing and checking take no time.
- Animations do not need it. They finish at once.
- If the app quits partway, `advance` stops there.
- A timer that keeps setting itself with no delay cannot hold the clock still. After it has fired 16 times in a row, the clock moves on by up to 16 ms at a time.

This clock belongs to `ui.Scene`. Code that reads the system clock or sleeps by itself still gets real time. So does anything running outside `on`.

## Why a replay gives the same result

`stagehand run` starts a new process for each file, so no state is left from an earlier run. Within it:

- input arrives in the order of the file, one step at a time
- each step ends when the app has settled
- timers fire at the same point on the clock
- node ids and paths come from view keys, not from memory addresses

What is left is up to your app. State that comes from files, the network, random numbers or the date can differ between runs. Pass fixed values in with `--arg` and build your start state from them.

## Recording

`stagehand launch APP --record FILE` creates the file once the app is ready, then writes it again after every command that succeeds. Failed commands are left out, and so are `tree` and `stop`. You can explore, get things wrong, and still end up with a clean file.

A recording starts out as a list of actions. Add an `expect` after each one that matters. Without them a replay only shows that the controls can still be found.

It will not record over an existing file.

## Next

[Run scenarios in CI](../../guides/ci/), or read the [file format](../../reference/scenarios/).
