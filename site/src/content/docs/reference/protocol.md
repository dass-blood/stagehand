---
title: Wire protocol
description: Protocol version 1. Requests, selectors, checks, replies, error codes and how to reach a running session.
---

One JSON object per line in each direction, in UTF-8. This page follows [docs/protocol.md](https://github.com/dass-blood/stagehand/blob/main/docs/protocol.md), which also comes with every archive. For working examples, see [Drive an app over JSON](../../guides/client/).

## Start and end

Start the app with `STAGEHAND=1` in its environment. When it is ready it prints:

```json
{"event":"ready","protocol":1}
```

After that it prints one reply per request, in order. It exits with status 0 after `quit` or at the end of its input. Blank lines are ignored, and the last line may lack its newline.

## Requests

Every request has an `op`. Over stdio it may have a `seq` number, which the reply repeats, or 0 if there was none. Unknown keys are an error, and so are a key given twice and a key set to `null`.

| `op` | Keys | Effect |
|---|---|---|
| `tree` | | returns the whole tree |
| `click` | selector | activates the control. Focuses it if it is a text field |
| `type` | `text`, `clear`, selector (optional) | focuses the field, then inserts `text` at the caret in one edit. `clear: true` replaces the contents |
| `key` | `chord`, selector (optional) | focuses the control, then presses the key |
| `scroll` | `dy`, selector | turns the wheel over the node by `dy` points. Positive reveals what is below |
| `expect` | selector, [checks](#checks) | checks the screen |
| `advance` | `ms` | moves the clock by up to 86400000 ms, firing timers in order. Refused if the clock would pass its end, 292 years on |
| `quit` | | ends the process |

Each action runs frames until the app settles, so the next request sees the result.

```json title="Examples"
{"seq":1,"op":"tree"}
{"seq":2,"op":"click","role":"button","name":"Add one"}
{"seq":3,"op":"type","text":"Renew passport","path":"root/new/draft"}
{"seq":4,"op":"key","chord":"shift+tab"}
{"seq":5,"op":"advance","ms":1000}
```

Chords are written as for [`stagehand key`](../cli/#key).

## Selectors

| Key | Matches |
|---|---|
| `role` | `group`, `grid`, `scroll_area`, `list`, `list_item`, `heading`, `text`, `button`, `text_field`, `switch`, `dialog`, `embed`, `radio_button`, `image` |
| `name` | the whole accessible name |
| `name_contains` | part of the name |
| `path` | view keys joined by `/`. `#N` is the row declared with index `N` |
| `id` | 16 lowercase hex digits from a tree |
| `index` | the Nth match of the other keys, from 0 |

All given keys must hold. `id` and `path` exclude each other. Everything except `expect` needs exactly one match.

## Checks

`expect` also takes `text` and `text_contains`, which look at both name and value. Then at most one of:

| Keys | Passes when |
|---|---|
| none | at least one node matches |
| `count` | exactly that many match |
| `absent: true` | none match |
| any of `value`, `checked`, `selected`, `disabled`, `focused` | exactly one matches and is in that state |

A button has no `value` and cannot be `checked`. Asking for either fails, even for `""` or `false`. The [nodes](#nodes) table says which nodes have them.

`quit: true` checks that the app asked to quit. It can stand alone.

## Replies

```json
{"seq":2,"ok":true,"target":{"id":"81a4ce0877c5f37a","role":"button","name":"Add one"}}
```

| Key | On | Meaning |
|---|---|---|
| `seq` | all, over stdio | the number from the request |
| `ok` | all | whether the request succeeded |
| `error` | failures | what went wrong |
| `tree` | `tree` | the root nodes |
| `target` | `click`, `scroll`, `type`, `key` | the node as it was just before the input. Left out for `key` with no focus |
| `matches` | `expect` | how many nodes matched |
| `handled` | `key` | whether the app or toolkit used the key |
| `app_quit` | any | `true` once the app has asked to quit |

`ok` is always there. If it is `true` there is no `error`, and if it is `false` there is one, with a `code` and a `message`. The client ends the app over a reply that breaks this rule.

### Nodes

| Key | Present |
|---|---|
| `id`, `role`, `name` | always |
| `value` | on a text field, or if the node has one |
| `checked` | on a switch or radio button, or if the node is checked |
| `selected`, `expanded`, `disabled`, `read_only`, `focused` | only when true |
| `pos`, `of` | on a row in a list. The position counts from 1 |
| `near` | only on the candidates of an `ambiguous` error, and of an `index` that is out of range |
| `children` | if there are any |

## Errors

```json
{"seq":3,"ok":false,"error":{"code":"ambiguous","message":"...","candidates":[{"id":"...","role":"button","name":"Remove","near":"Buy milk"}]}}
```

| `code` | Meaning |
|---|---|
| `bad_request` | not JSON, an unknown op, key or role, a value that cannot be read, or keys that contradict each other |
| `no_match` | nothing matched, and `candidates` are the nearest nodes. Or `index` was out of range, and they are the nodes that did match |
| `ambiguous` | several matched. `candidates` lists them in `index` order, with a named sibling in `near` |
| `disabled` | the control is disabled |
| `unreachable` | the control is scrolled out of view or covered |
| `not_actionable` | the node is not a control |
| `not_editable` | `type` was aimed at something other than an editable single-line field |
| `duplicate_id` | the app gave two views under one parent the same key, so their nodes cannot be told apart. From `tree`, or from a request that picked one of them |
| `expect_failed` | the check did not hold. `candidates` shows what was there |
| `app_quit` | the app has quit and takes no more input |

At most 12 candidates are listed. A failed request sends the app no message. A `type` refused because the field is read-only may still have moved focus.

The client adds these for problems with the process itself:

| `code` | Meaning | Exit status |
|---|---|---|
| `launch_failed` | the app or session did not start | 3 |
| `app_exited` | the app ended during a request, or badly after `quit` | 3 |
| `timeout` | the app did not answer in time | 3 |
| `no_session` | there is no session with that name, or it ended | 3 |
| `protocol_error` | the app sent a malformed or oversized reply, or refused to quit | 3 |
| `record_failed` | a step passed but the scenario file could not be written | 1 |

`bad_request` gives exit status 2. All the others give 1.

## Sessions

A session started with `stagehand launch` accepts the same requests on a Unix socket, `NAME.sock` in the [session directory](../cli/#session-files). There is no greeting, and replies have no `seq`. It takes one client at a time. `quit` also ends the session. One with any key besides `op` and `seq` is refused.

On Windows a session listens on `127.0.0.1` instead, on a port the system picks. `NAME.port` holds one line, `PORT TOKEN`. Connect to the port and send the token as the first line, then requests as above. A wrong token, or no whole one within a second, gets the connection closed with no answer.

The file keeps other users out, so it is only as private as its directory. `STAGEHAND_TCP=1` makes the client do the same on Linux and macOS.

## Limits

The client does not read JSON nested more than 256 levels deep, which is a tree about 128 nodes deep. It treats such a reply as noise and times out.

A line can be at most 8388608 bytes long in either direction. A longer request gets a `bad_request` with `seq` 0, and the next line is read as usual. A longer reply ends the app.

## Versions

The number in the greeting changes when an existing client or scenario would stop working or mean something else. New keys and ops can be added without that. An older app refuses a key it does not know, so a request never matches more than it should.
