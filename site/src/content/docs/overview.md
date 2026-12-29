---
title: Overview
description: What stagehand does, how its library and client fit together, and when a different kind of test is the better choice.
---

stagehand drives a Blood `pkg/ui` app from another process, through the app's accessibility tree. It opens no window and needs no GPU or display server.

## Why it exists

A UI test that starts a real window needs a display on every machine that runs it. It clicks at coordinates, waits for things to settle, and breaks when a margin changes.

A `pkg/ui` app already describes its interface in a form that avoids all of that. Every frame produces an accessibility tree with a role, a name and a state for each control. stagehand reads that tree and acts on it:

- **Controls are found by meaning.** You ask for the button named "Add", not for the pixel at 312, 88.
- **Doubt is an error.** A selector that matches two buttons clicks neither. You get both, with something next to each to tell them apart.
- **Time is an input.** The app's clock moves when you say so, so a one-second timer costs no waiting.

## The two parts

| Part | What it is | Where it goes |
|---|---|---|
| Library | A Blood package, `stagehand`. It runs your `draw` and `on` functions headless and answers JSON requests on stdin and stdout. | Your app's `package.blood` |
| Client | A command line program, also `stagehand`. It starts the app, finds controls, acts, checks and replays scenarios. | Your `PATH` |

The client is a separate package with no dependency on the library, so apps do not pull it in. The [wire protocol](../reference/protocol/) between them is public. You can [write your own client](../guides/client/).

## One command, end to end

This is what happens when you run `stagehand click --role button --name "Add one"`:

1. The client connects to the session that `stagehand launch` left running, and sends `{"op":"click","role":"button","name":"Add one"}`.
2. The library looks through the current accessibility tree. Exactly one node has to match, and it has to be an enabled control within reach.
3. It activates the control. Your `on` function gets the message, exactly as it would in a window.
4. It runs frames until the app settles, then replies with the node it hit.
5. The client exits with status 0. If anything was refused, it prints why and exits with 1.

## When to use something else

stagehand tests behaviour. It cannot tell you that a label is cut off or a colour is wrong, because nothing is drawn. It cannot attach to an app that is already running in a window either. Read the [known limitations](../compatibility/limits/) before you plan a test suite around it.

For logic that needs no interface, call your `on` function from a normal Blood test. For one step in between, use the library [inside `blood test`](../guides/instrument/#test-without-a-second-process) with no client.

## Next

[Install the client](../installation/), then follow the [quick start](../quickstart/).
