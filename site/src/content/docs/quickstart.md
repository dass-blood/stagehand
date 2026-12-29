---
title: Quick start
description: Build the checklist example, trigger an ambiguous selector, fix it with a path and replay a recorded scenario.
---

In about five minutes you will drive a small to-do app from the shell, get a click refused, fix the selector, and replay the session as a test.

You need Git, [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) and Clang 16 or newer. The commands are for Linux and macOS. On Windows, add `.exe` to the names of the programs you build.

## 1. Build the client and the app

Start in an empty directory:

```sh
git clone https://github.com/dass-blood/stagehand
cd stagehand
blood pkg fetch
blood build stagehand.cli.main -o stagehand
blood build checklist.main -o checklist
export PATH="$PWD:$PATH"
```

`export` puts the client on the `PATH` of this shell only. Stay in this directory for the rest of the page.

## 2. Launch it and look around

```sh
stagehand launch ./checklist --record session.json
stagehand tree
```

`launch` prints nothing when it works. No window opens. `tree` prints what the app shows:

```text title="Output"
group
  heading "Checklist"
  text "1 of 3 done"
  group
    text_field "New item" value=""
    button "Add" disabled
  group
    group
      switch "Buy milk" unchecked
      button "Remove"
    group
      switch "Water plants" checked
      button "Remove"
    group
      switch "Call the bank" unchecked
      button "Remove"
  group
    button "Clear done"
    button "Quit"
    text "Saved"
```

## 3. Get refused

Every row has a button named "Remove". Ask for one without saying which:

```sh
stagehand click --role button --name Remove
```

```text title="Output on stderr, exit status 1"
stagehand: ambiguous: 3 nodes match role="button" name="Remove"; add path, id or index
candidates:
  [0] button "Remove" (near "Buy milk") #9b808f6b33a1c654
  [1] button "Remove" (near "Water plants") #75591ed164a3a229
  [2] button "Remove" (near "Call the bank") #a5c3205ace506872
```

Nothing was clicked. `near` is a named sibling of each button, so you can see which row it is in.

## 4. Say which one

A path follows the view keys in the app's `draw` function. In [checklist.blood](https://github.com/dass-blood/stagehand/blob/main/examples/checklist/checklist.blood), the column `root` holds `items`, which holds a row `item-2`, which holds the button `remove`:

```sh
stagehand click --path root/items/item-2/remove
stagehand expect --name "Water plants" --absent
stagehand expect --text "0 of 2 done"
```

All three succeed without printing anything.

## 5. Move the clock

The app says "Saving" after a change and "Saved" one second later. Its clock is standing still, so you can check both:

```sh
stagehand expect --text Saving
stagehand advance 1000
stagehand expect --text Saved
stagehand stop
```

`stop` ends the app and the session.

## 6. Replay the recording

`--record` saved every command that succeeded. Run them again in a fresh process:

```sh
stagehand run ./checklist session.json
```

```text title="Output"
ok     1  click path="root/items/item-2/remove"
ok     2  expect name="Water plants" absent=true
ok     3  expect text="0 of 2 done"
ok     4  expect text="Saving"
ok     5  advance ms=1000
ok     6  expect text="Saved"
passed: 6 of 6 steps, session.json
```

The refused click is not in there, and neither is `tree`. The repository has a longer scenario for the same app:

```sh
stagehand run ./checklist examples/checklist/scenario.json
```

Its last line is `passed: 17 of 17 steps, examples/checklist/scenario.json`.

## Clean up

```sh
rm -f session.json checklist stagehand
```

## Next

- [Add stagehand to your own app](../guides/instrument/)
- [Run scenarios in CI](../guides/ci/)
- [Learn how selectors match](../concepts/selectors/)
