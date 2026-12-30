# Protocol, version 1

One JSON object per line in each direction, UTF-8, over the app's stdin and stdout. Start the app with `STAGEHAND=1` in its environment. When it is ready it prints:

```json
{"event":"ready","protocol":1}
```

After that it prints one reply per request, in order. It exits with status 0 after `quit` or at the end of its input. Blank lines are ignored, and the last line may lack its newline.

A session started with `stagehand launch` accepts the same requests on a Unix socket, without the greeting: `$STAGEHAND_DIR/NAME.sock`, or `$XDG_RUNTIME_DIR/stagehand/NAME.sock`, or `stagehand-UID/NAME.sock` in the temporary directory, which is `$TMPDIR` or `/tmp` (`/var/run/stagehand/NAME.sock` for root). Replies have no `seq` there. It takes one client at a time. A `quit` also ends the session; one with any key besides `op` and `seq` is refused.

On Windows a session listens on `127.0.0.1` instead, on a port the system picks. `%LOCALAPPDATA%\stagehand\NAME.port` (or `$STAGEHAND_DIR\NAME.port`) holds one line, `PORT TOKEN`. Connect to the port and send the token as the first line, then requests as above. A wrong token, or no whole one within a second, gets the connection closed with no answer. The file is what keeps other users out, so it is only as private as its directory. Setting `STAGEHAND_TCP=1` makes the client do the same on Linux and macOS, which is how that code is tested there.

## Requests

Every request has an `op`. Over stdio it may have a `seq` number, which the reply repeats (0 if there was none). Unknown keys are an error, and so are a key given twice and a key set to `null`. A request line can be at most 8388608 bytes long. A longer one gets a `bad_request` with `seq` 0, and the next line is read as usual.

| `op` | Keys | Effect |
|---|---|---|
| `tree` | | returns the whole tree |
| `click` | selector | activates the control; focuses it if it is a text field |
| `type` | `text`, `clear`, selector (optional) | focuses the field, then inserts `text` at the caret in one edit; `clear: true` replaces the contents |
| `key` | `chord`, selector (optional) | focuses the control, then presses the key |
| `scroll` | `dy`, selector | turns the wheel over the node by `dy` points; positive reveals what is below |
| `expect` | selector, checks | see below |
| `advance` | `ms` | moves the clock by up to 86400000 ms, firing timers in order; refused if the clock would pass its end, 292 years on |
| `quit` | | ends the process |

Each action runs frames until the app settles, so the next request sees the result.

### Selectors

| Key | Matches |
|---|---|
| `role` | `group`, `grid`, `scroll_area`, `list`, `list_item`, `heading`, `text`, `button`, `text_field`, `switch`, `dialog`, `embed`, `radio_button`, `image` |
| `name` | the whole accessible name |
| `name_contains` | part of the name |
| `path` | view keys joined by `/`; `#N` is the row declared with index `N` |
| `id` | 16 lowercase hex digits from a tree |
| `index` | the Nth match of the other keys, from 0 |

All given keys must hold. `id` and `path` exclude each other. Everything except `expect` needs exactly one match.

### Checks

`expect` also takes `text` and `text_contains`, which look at both name and value. Then at most one of:

- nothing more: at least one node matches
- `count`: exactly that many match
- `absent: true`: none match
- any of `value`, `checked`, `selected`, `disabled`, `focused`: exactly one matches and is in that state. A node without a `value` or `checked` of its own, such as a button, fails that check whatever it asks for, `""` and `false` included

`quit: true` checks that the app asked to quit. It can stand alone.

### Chords

Modifiers `cmd`, `shift`, `opt` (or `alt`) and `ctrl`, then a key, joined by `+`. Keys are a single character, `tab`, `enter`, `escape` (or `esc`), `backspace`, `space`, `insert`, `delete`, `home`, `end`, `pageup`, `pagedown`, `left`, `right`, `up`, `down`, `plus`, or `f1` to `f12`. `cmd` is `pkg/ui`'s primary modifier, which is Ctrl on a Linux or Windows keyboard.

## Replies

```json
{"seq":2,"ok":true,"target":{"id":"81a4ce0877c5f37a","role":"button","name":"Add one"}}
```

| Key | On |
|---|---|
| `tree` | `tree`: the root nodes |
| `target` | `click`, `scroll`, `type`, `key`: the node as it was just before the input; left out for `key` with no focus |
| `matches` | `expect`: how many nodes matched |
| `handled` | `key`: whether the app or toolkit used the key |
| `app_quit` | any: `true` once the app has asked to quit |

A node has `id`, `role` and `name`. It has `value` if it is a text field or has one, `checked` if it is a switch, a radio button or checked, `pos` and `of` in a list, and `children` if there are any. `selected`, `expanded`, `disabled`, `read_only` and `focused` appear only when true.

`ok` is always there. If it is `true` there is no `error`, and if it is `false` there is one, with a `code` and a `message`. The client ends the app over a reply that breaks this rule.

## Errors

```json
{"seq":3,"ok":false,"error":{"code":"ambiguous","message":"...","candidates":[{"id":"...","role":"button","name":"Remove","near":"Buy milk"}]}}
```

| `code` | Meaning |
|---|---|
| `bad_request` | not JSON, an unknown op, key or role, a value that cannot be read, or keys that contradict each other |
| `no_match` | nothing matched, and `candidates` are the nearest nodes; or `index` was out of range, and they are the nodes that did match |
| `ambiguous` | several matched; `candidates` lists them in `index` order, with a named sibling in `near` |
| `disabled` | the control is disabled |
| `unreachable` | the control is scrolled out of view or covered |
| `not_actionable` | the node is not a control |
| `not_editable` | `type` was aimed at something other than an editable single-line field |
| `duplicate_id` | the app gave two views under one parent the same key, so their nodes cannot be told apart; from `tree`, or from a request that picked one of them |
| `expect_failed` | the check did not hold; `candidates` shows what was there |
| `app_quit` | the app has quit and takes no more input |

At most 12 candidates are listed. A failed request sends the app no message. A `type` refused because the field is read-only may still have moved focus.

The client adds `launch_failed`, `app_exited`, `timeout` and `no_session` for problems with the process itself, `protocol_error` when the app sends a malformed or oversized reply or refuses to quit, and `record_failed` when a step passed but the scenario file could not be written.

The client does not read JSON nested more than 256 levels deep, which is a tree about 128 nodes deep. It treats such a reply as noise and times out. It stops at a line of more than 8388608 bytes on the app's stdout.
