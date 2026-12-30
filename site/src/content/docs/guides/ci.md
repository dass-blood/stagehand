---
title: Record and replay in CI
description: Turn a manual session into a scenario file, run it on every push and keep a JSON report when it fails.
---

Record a session once, check the file in, and let `stagehand run` repeat it on every push. It needs no display, no sleeps and no retries.

The examples use the `lamp` app from [Instrument a pkg/ui app](../instrument/). Use your own names.

## 1. Record

```sh
mkdir -p tests
stagehand launch ./lamp --record tests/lamp.json
stagehand expect --text "Lamp is off"
stagehand click --role button --name Switch
stagehand expect --text "Lamp is on"
stagehand stop
```

Commands that fail are not saved, so you can feel your way. The file is written after each step.

## 2. Tidy the file

It is plain JSON. You can join lines, reorder steps and add checks by hand:

```json title="tests/lamp.json"
{
  "stagehand": 1,
  "steps": [
    { "op": "expect", "text": "Lamp is off" },
    { "op": "click", "role": "button", "name": "Switch" },
    { "op": "expect", "text": "Lamp is on" }
  ]
}
```

Before you commit it:

- Replace `id` and `index` with a role and name, or a path. They are harder to read, and an index moves when rows do.
- Put an `expect` after each action that matters. A click that succeeds only shows that the button was there.
- Start with an `expect` on the first screen, so a changed start state fails there and not five steps later.

## 3. Run it

```sh
stagehand run ./lamp tests/lamp.json
```

```text title="Output"
ok     1  expect text="Lamp is off"
ok     2  click role="button" name="Switch"
ok     3  expect text="Lamp is on"
passed: 3 of 3 steps, tests/lamp.json
```

Each file gets a fresh process. The run stops at the first step that fails. To run several, loop over them:

```sh
status=0
for file in tests/*.json; do
  stagehand run ./lamp "$file" || status=1
done
exit "$status"
```

Put that in a script. In an interactive shell, `exit` closes the shell.

## 4. Add it to GitHub Actions

This uses the same setup step as stagehand's own CI. It installs Clang 19 and Blood on the runner and fetches the packages in your `package.lock`, so commit that file.

```yaml title=".github/workflows/ui.yml"
name: UI
on: [push, pull_request]
permissions:
  contents: read
env:
  STAGEHAND_VERSION: v0.1.0
jobs:
  replay:
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: dass-blood/stagehand/.github/actions/setup-blood@5919e3416909eaf4c94d709c6d086f83c785691a # v0.1.0
        with:
          version: "0.0.25"
      - name: Install the client
        run: |
          name="stagehand-$STAGEHAND_VERSION-linux-x86_64"
          url="https://github.com/dass-blood/stagehand/releases/download/$STAGEHAND_VERSION"
          cd "$RUNNER_TEMP"
          curl -fsSLO "$url/$name.tar.gz"
          curl -fsSLO "$url/SHA256SUMS.txt"
          sha256sum --ignore-missing -c SHA256SUMS.txt
          tar xzf "$name.tar.gz"
          echo "$RUNNER_TEMP/$name" >> "$GITHUB_PATH"
      - name: Build the app
        run: blood build lamp.main -o lamp
      - name: Replay
        run: stagehand run ./lamp tests/lamp.json
```

Use one version for the client and for the library in your `package.blood`. They check each other's protocol version when they start, but new selectors and checks can arrive without a version change.

## Keep a report

`--json` prints one report on stdout instead of the lines above. The exit status stays the same.

```yaml
      - name: Replay
        run: stagehand run ./lamp tests/lamp.json --json > report.json
      - name: Show the failure
        if: failure()
        run: jq '.error' report.json
```

[Scenario format](../../reference/scenarios/#the-json-report) describes its keys.

## What the exit status tells you

| Status | Meaning | Look at |
|---|---|---|
| 0 | every step passed and the app exited cleanly | |
| 1 | a step failed | the app's behaviour, or a selector that no longer fits |
| 2 | the file or the command line is wrong | the scenario |
| 3 | the app crashed, hung or never started | the app's last output, which is printed below the error |

A slow runner may need more than the default 10 seconds for a start. Use `--timeout 30`.

## Next

When a replay fails, start with [troubleshooting](../troubleshooting/).
