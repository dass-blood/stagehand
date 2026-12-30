---
title: Scenario format
description: The JSON file that stagehand run replays and launch --record writes, and the report that run --json prints.
---

A scenario is a JSON file with a version and a list of steps. Each step is a [protocol request](../protocol/#requests).

```json title="examples/counter/scenario.json"
{
  "stagehand": 1,
  "steps": [
    { "op": "expect", "text": "Clicked 0 times" },
    { "op": "click", "role": "button", "name": "Add one" },
    { "op": "click", "role": "button", "name": "Add one" },
    { "op": "expect", "text": "Clicked 2 times" },
    { "op": "key", "chord": "enter", "role": "button", "name": "Add one" },
    { "op": "expect", "text": "Clicked 3 times" },
    { "op": "click", "role": "button", "name": "Reset" },
    { "op": "expect", "text": "Clicked 0 times" }
  ]
}
```

## Top level

| Key | Type | Required | Meaning |
|---|---|---|---|
| `stagehand` | number | yes | version of the file format, `1` |
| `steps` | array | yes | the steps, at least one |

Any other key is an error. JSON has no comments, so put notes in the file name or the commit.

## Steps

| `op` | Required keys | Optional keys |
|---|---|---|
| `click` | a selector | |
| `type` | `text` | a selector, `clear` |
| `key` | `chord` | a selector |
| `scroll` | `dy`, a selector | |
| `expect` | a selector, `text`, `text_contains` or `quit` | the other checks |
| `advance` | `ms` | |
| `tree` | | |

Selector keys are `role`, `name`, `name_contains`, `path`, `id` and `index`. Checks are `count`, `absent`, `value`, `checked`, `selected`, `disabled`, `focused` and `quit`. Command line flags use hyphens and the file uses underscores, so `--name-contains` is `name_contains`. `--no-checked` is `"checked": false`.

A step must not set `seq`. `quit` is not a step, because `run` sends it at the end.

## Errors in a file

The frame is checked before the app starts. These go to stderr, with exit status 2:

```text
stagehand: bad_request: v.json: expected an object with "stagehand": 1
stagehand: bad_request: v.json: steps must be a non-empty list
stagehand: bad_request: v.json: unknown key 'name'
stagehand: bad_request: v.json: step 1 needs an op: click, type, key, scroll, expect, advance, tree
stagehand: bad_request: v.json: step 1 must not set seq
stagehand: bad_request: v.json: step 1: key 'name' is null; give it a value or leave it out
stagehand: bad_request: v.json: key 'steps' is there twice in one object
```

The other keys inside a step are checked by the app when it gets there. A misspelt one fails that step, also with exit status 2:

```text
FAIL   1  click nmae="Add one"
          bad_request: field `nmae`: expected a known field, found Token.Str at 1:15 (byte 14)
failed: 0 of 1 steps, v.json
```

## The JSON report

`stagehand run APP SCENARIO.json --json` prints one object:

```json title="Output for a scenario with one step"
{
  "ok": true,
  "scenario": "one.json",
  "passed": 1,
  "total": 1,
  "steps": [
    {
      "step": 1,
      "request": {
        "op": "expect",
        "text": "Clicked 0 times"
      },
      "ok": true,
      "matches": 1
    }
  ]
}
```

| Key | Meaning |
|---|---|
| `ok` | whether every step passed and the app left cleanly |
| `scenario` | the file, as you gave it |
| `passed`, `total` | steps that passed, and steps in the file |
| `steps` | the steps that ran. Each has its number, the request and the keys of the [reply](../protocol/#replies) |
| `error` | the error that ended the run. Only on failure |

If the app fails to start, `steps` is empty and `error` says why. If the file itself is refused, you get a single line with `ok` and `error` and none of the other keys.

## Recorded files

`stagehand launch APP --record FILE` writes this format, with one key per line. `tree` steps are allowed in a file but never recorded. See [recording](../../concepts/time/#recording).
