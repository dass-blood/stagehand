---
title: Build and test
description: Check, lint and test the workspace with Blood 0.0.25, run one end-to-end test, and build this website.
---

You need Blood 0.0.25 on your `PATH` and Clang. CI uses Clang 19 on Linux. On Windows you also need the Visual Studio C++ build tools.

```sh
git clone https://github.com/dass-blood/stagehand
cd stagehand
blood pkg fetch
```

## Everything

Run these from the root. They cover every package in the workspace.

```sh
blood check
blood lint
blood test
blood run stagehand.e2e.main
```

```text title="What success looks like"
ok: check
ok: 0 lint findings
ok listed=0 picked=36 executed=36 passed=36 failed=0 skipped=0 refused=0
54 of 54 end-to-end tests passed in 3244 ms
```

Those are the last lines of each command, from Linux x86-64 on 30 December 2026. Times vary. `blood test` runs again as part of the last command.

`tests/run.sh` is short for `blood pkg fetch` followed by `blood run stagehand.e2e.main`.

## Unit tests

`src/stage_tests.blood` tests the library against a small form, and `src/clock_tests.blood` looks inside it. `cli/src/cli_tests.blood` tests how the client builds requests and reads files. To run some of them:

```sh
blood test -k "chords"
```

## End-to-end tests

`stagehand.e2e.main` builds the client, both examples and `fake_app` into `build/`. Then it drives them the way a user would, each test in its own session directory and with no display.

| Group | Covers |
|---|---|
| `counter` | a whole session, the tree, ids, two sessions at once, the shipped scenario |
| `checklist` | ambiguity, typing, the clock, recording, quitting |
| `client` | crashes, hangs, malformed replies, bad scenario files, recordings, the session directory, the socket |
| `tcp` | the same sessions over a TCP port, and a wrong token |

Run one of them:

```sh
blood run stagehand.e2e.main -- --only "counter: session"
blood run stagehand.e2e.main -- --no-build --only "counter: session"
```

`--no-build` tests whatever is in `build/`, so leave it out after you change code. Run one Blood build at a time in a checkout. A second one cancels the first.

## In CI

[ci.yml](https://github.com/dass-blood/stagehand/blob/main/.github/workflows/ci.yml) runs the four commands on Linux x86-64 and arm64, macOS arm64 and Windows x86-64. It also cross-compiles for macOS x86-64 and Windows arm64. [release.yml](https://github.com/dass-blood/stagehand/blob/main/.github/workflows/release.yml) runs all of that before it packs the six archives. A change to documentation alone does not start ci.yml. [pages.yml](https://github.com/dass-blood/stagehand/blob/main/.github/workflows/pages.yml) builds this site when something in `site/` or `assets/` changes.

## This website

The site is built with Astro Starlight and needs Node 24.24.0:

```sh
cd site
npm ci
npm run build
npm run preview
```

Search only works in the built site, not under `npm run dev`.

The replay on the start page comes from the real program. After a change to the checklist or to the client's output, build both and record it again:

```sh
blood run stagehand.e2e.main
cd site
npm run capture
```

That runs the commands in `src/cues.json` and rewrites `src/replay.json`.
