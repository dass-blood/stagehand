---
title: Selectors and ambiguity
description: How role, name, path, id and index narrow down to one node, and how to read the candidates when they do not.
---

A selector names one node. Every part you give has to hold, and an action needs exactly one match. Zero or several is an error, and the app receives no message.

## The parts

| Flag | Matches | Use it for |
|---|---|---|
| `--role ROLE` | the kind of node, such as `button` | narrowing a name |
| `--name NAME` | the whole accessible name | most controls |
| `--name-contains TEXT` | part of the name | names with a count or date in them |
| `--path PATH` | the chain of view keys | rows that repeat the same controls |
| `--id ID` | 16 hex digits printed by `tree --ids`, without the `#` | a quick try in the shell |
| `--index N` | the Nth match of the other parts, from 0 | a list where only the position matters |

`--id` and `--path` exclude each other. Names are compared exactly, including case.

The best selector is the one a person would use: role and name. It keeps working when you move the control. It fails when you rename it, and that is often worth knowing.

## Reading an ambiguity error

In the [checklist](https://github.com/dass-blood/stagehand/tree/main/examples/checklist), after "Clear done" has removed one of three items:

```sh
stagehand click --role button --name Remove
```

```text title="Output on stderr, exit status 1"
stagehand: ambiguous: 2 nodes match role="button" name="Remove"; add path, id or index
candidates:
  [0] button "Remove" (near "Buy milk") #9b808f6b33a1c654
  [1] button "Remove" (near "Call the bank") #a5c3205ace506872
```

Each line gives you a way out:

- `[1]` is the number for `--index 1`.
- `near "Call the bank"` is the first sibling that has a different name. It tells you which row you are looking at. You cannot select by it.
- `#a5c3205ace506872` is the node's id. Leave out the `#` when you pass it on: `--id a5c3205ace506872`.

At most 12 candidates are listed.

## Paths

A path is made of the keys you pass in `draw`, joined with `/`. This code

```rust title="From examples/checklist/checklist.blood"
v.col("items", ui.Box { gap: 6.0 }) { mut v =>
    for it in s.items {
        v.row("item-${it.id}", ui.Box { gap: 8.0 }) { mut v =>
            let id = it.id
            v.toggle_on("done", it.title, it.done, { _ => .Toggle { id } })
            v.button("remove", "Remove", .Remove { id })
        }
    }
}
```

sits inside `v.col("root", ..)`, so the last button is

```sh
stagehand click --path root/items/item-3/remove
```

A path starts at the root and has to be complete. A row declared by number, with `v.row_ix(4, ..)`, is `#4`: `rows/#4/open`.

Paths and ids are the same in every run, because `pkg/ui` works ids out from the keys. If your row keys come from data, as `item-3` does here, a row keeps its path when the rows above it go away. An index does not. That makes a path the better choice for a scenario file.

## When nothing matches

You get the nearest nodes instead: the same role under other names, or the same name under other roles, or every control.

```text title="stagehand click --role button --name Delete, exit status 1"
stagehand: no_match: no node matches role="button" name="Delete"
nearest:
  button "Add" #6177b730606fea92
  button "Remove" #9b808f6b33a1c654
  button "Remove" #105ad5ce7cb547c7
  button "Clear done" #297472664d37db39
  button "Quit" #1cd2605bcdcbada2
```

A role that does not exist is a usage error, exit status 2. The message lists the 14 roles.

## A match that cannot be used

One match is not always enough. These also leave the app untouched:

| Code | The node |
|---|---|
| `disabled` | is a disabled control |
| `unreachable` | is a control scrolled out of view or covered |
| `not_actionable` | takes no input, like a heading |
| `not_editable` | is not an editable single-line field, for `type` |

[Troubleshooting](../../guides/troubleshooting/) has a fix for each.

## Checks count matches

`expect` is the exception to "exactly one". By default it passes when at least one node matches. `--count` and `--absent` change the number it wants, and state checks such as `--checked` go back to exactly one. See [`expect`](../../reference/cli/#expect).
