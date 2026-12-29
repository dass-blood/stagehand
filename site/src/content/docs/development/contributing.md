---
title: Contributing
description: What to do before a pull request, and where to make changes to the protocol, controls and selectors.
---

Bug reports and small fixes are welcome as they are. For a new command, selector or protocol change, [open an issue](https://github.com/dass-blood/stagehand/issues/new/choose) first, so we can agree on the shape before you write it.

This page is the short version. [CONTRIBUTING.md](https://github.com/dass-blood/stagehand/blob/main/CONTRIBUTING.md) has the full steps.

## Report a bug

Include the smallest scenario that shows it, the output, your system, and `stagehand --version` and `blood --version`. If the problem also happens without stagehand, it belongs with [Blood](https://github.com/anomalyco/blood/issues).

Do not put security problems in a public issue. See [Security](../security/).

## Before a pull request

- [Build and test](../tests/) covers the commands. `blood check` and `blood lint` report nothing, and `blood test` and `tests/run.sh` pass.
- New behaviour has a test that fails without the change.
- `docs/protocol.md`, the README and this site match the code.
- Nothing from `build/` is committed.
- It is one change. The subject says what it does, as an instruction: "Refuse empty paths".

## Change the protocol

Keep these three in step:

| File | Holds |
|---|---|
| `src/protocol.blood` | the types |
| `src/stage.blood` | what each request does |
| `docs/protocol.md` | the description for people who write clients |

An optional key or a new op is compatible and needs no new version. Raise the version if an existing client or scenario would stop working or mean something else. It is in two places, `src/protocol.blood` and `cli/src/app.blood`, because the client does not depend on the library.

A new op also needs a command in `cli/src/main.blood`. If scenarios may use it, add it to `STEP_OPS` in `cli/src/scenario.blood`.

## Add a control

When `pkg/ui` gains an accessibility role:

1. Add its name to `ROLES` in `src/stage.blood`. The order has to follow `ui.engine.Role`.
2. If it takes input, add it to `is_control`. If it always has an on or off state, add it to `has_checked`.
3. Add it to the `role` row in `docs/protocol.md`.
4. Put one in the form in `src/stage_tests.blood`, and test finding it, using it and reading its state.

## Add a selector

A selector key has to reach every request that takes one: the types in `src/protocol.blood`, `matching` in `src/stage.blood`, and the flags in `cli/src/main.blood`.

Selectors narrow. Every key has to hold, an action needs exactly one match, and anything else is an error that lists candidates and touches nothing. Please keep it that way.

## Edit this site

Pages are Markdown files in [`site/src/content/docs`](https://github.com/dass-blood/stagehand/tree/main/site/src/content/docs). Run a command before you document it, and paste what it printed. [Build the site](../tests/#this-website) to check your change.
