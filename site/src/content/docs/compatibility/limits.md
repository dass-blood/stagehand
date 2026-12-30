---
title: Known limitations
description: What stagehand 0.1.0 cannot see or do, and what to use instead.
---

These hold for version 0.1.0.

## What it cannot see

- **Pixels, layout and fonts.** Nothing is drawn. Text is measured with stand-in metrics, so lines can wrap in other places than in the real window. Look at the app, or compare screenshots, for those.
- **Rows that `v.list` has not realized.** They are not in the tree until they scroll near the view. Rows hidden inside a `v.scroll` are in the tree, but need a `scroll` before they can be clicked.
- **State that changes outside `on`.** Results of background I/O do not show up. Give the app a fixed start state with `--arg`, or send the result through a message.
- **Real time.** The [virtual clock](../../concepts/time/) covers timers set with `cmds.after`. Code that reads the system clock is not affected by `advance`.

## What it cannot do

- **Attach to a running app or a real window.** The app has to be built with the library and started by a client.
- **Use the mouse at a point.** `click` activates a control the way a screen reader does. Hover, drag and `v.on_input` pointer handlers are not covered.
- **Type into `v.editor`.** `type` works on single-line fields.
- **Drive several windows.** There is no support for `ui.app.Runner`.
- **Run an app natively on Windows arm64.** [Blood cannot build `pkg/ui` there](../platforms/#windows-arm64).

## Sizes

| Limit | Value |
|---|---|
| Candidates in one error | 12 |
| One `advance` | 86,400,000 ms |
| Depth of a tree the client can read | about 128 nodes |
| Lines of app output quoted after a crash | 20 |
| One request or reply | 8,388,608 bytes |
| One line of app output quoted after a crash | 1,048,576 bytes |
| The app's clock | 292 years |
| Clients on one session at a time | 1. Others wait |

## If one of these blocks you

[Open an issue](https://github.com/dass-blood/stagehand/issues/new/choose) and describe what you are trying to test. The [contributing page](../../development/contributing/) explains how a new control or selector is added.
