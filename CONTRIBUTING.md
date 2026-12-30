# Contributing to stagehand

Bug reports and small fixes are welcome as they are. For a new command, selector or protocol change, open an issue first so we can agree on the shape before you write it.

## Setup

You need [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) on your `PATH` and Clang. Clang 19 is what CI uses on Linux. On Windows you also need the Visual Studio C++ build tools.

```sh
git clone https://github.com/dass-blood/stagehand
cd stagehand
blood pkg fetch
```

| Path | What is there |
|---|---|
| `src/` | the library an app links: requests in, accessibility tree out |
| `cli/` | the `stagehand` client; uses only Blood's `std` |
| `examples/` | `counter` and `checklist`, both driven by the tests |
| `tests/e2e/` | the end-to-end tests |
| `tests/fake_app/` | an app that crashes, hangs or answers nonsense on request |
| `docs/protocol.md` | the protocol reference |
| `site/` | the [documentation site](https://dass-blood.github.io/stagehand/) |

## Checks

Run these from the root. They cover every package in the workspace.

```sh
blood check
blood lint
blood test
tests/run.sh
```

`blood test` runs the unit tests in `src/stage_tests.blood` and `cli/src/cli_tests.blood`. `tests/run.sh` builds the client, the examples and `fake_app` into `build/`, runs the unit tests again and then the end-to-end tests. Without a POSIX shell, run `blood run stagehand.e2e.main` instead; it is the same thing.

While working on one test:

```sh
blood test -k "chords"
tests/run.sh --only "counter: session"
tests/run.sh --no-build --only "counter: session"
```

`--no-build` tests whatever is already in `build/`, so leave it out after changing code. Run one Blood build at a time in a checkout: a second one cancels the first.

CI runs the same four steps on Linux x86-64 and arm64, macOS arm64 and Windows x86-64. It also cross-compiles for macOS x86-64 and Windows arm64. It does not start for a change to documentation alone.

The site repeats much of the README and `docs/protocol.md`, so a change to those usually needs one there. To build it, with Node 24:

```sh
cd site
npm ci
npm run build
```

## Changing the wire protocol

Requests and replies are the types in `src/protocol.blood`. `src/stage.blood` carries them out, and `docs/protocol.md` describes them for people who write their own client. Keep the three in step.

Adding an optional key or a new op is compatible and needs no version change. An older app refuses a key it does not know, which is intended: a misspelt selector must fail, not match more than it should.

Raise the version if an existing client or scenario would stop working or mean something else. It is in two places, because the client does not depend on the library:

- `PROTOCOL` in `src/protocol.blood`
- `PROTOCOL` in `cli/src/app.blood`

Update the title and the greeting in `docs/protocol.md`, and the tests that spell the version out (`grep -rn protocol src/stage_tests.blood tests`). Scenario files have their own version, `SCENARIO_VERSION` in `cli/src/scenario.blood`.

For a new op:

1. Add a variant to `Request` and a case to `run` in `src/stage.blood`. Add its name to the "op must be one of" message in `Stage.handle`.
2. Add a command to `cli/src/main.blood` and a case to `request_of`.
3. If scenarios may use it, add it to `STEP_OPS` in `cli/src/scenario.blood`.
4. Test the op in `src/stage_tests.blood` and the command line in `cli/src/cli_tests.blood`.
5. Document it in `docs/protocol.md`, the README and the site.

## Adding a control

When `pkg/ui` gains an accessibility role:

1. Add its name to `ROLES` in `src/stage.blood`. The array is indexed by `ui.engine.Role.raw()`, so the order matters.
2. If it takes input, add it to `is_control`. If it always has an on/off state, add it to `has_checked`.
3. If activating it is not enough to operate it, see how `click` treats text fields.
4. Add it to the `role` row in `docs/protocol.md`.
5. Put one in the form in `src/stage_tests.blood` and test finding it, acting on it and reading its state. If it is worth showing, use it in an example too.

A new state is a field on `NodeInfo`, filled in by `info`, and a word in `STATES` in `cli/src/show.blood`. To check it with `expect`, add it to `Request.Expect`, `Want` and the client's `Expect` as well.

## Adding a selector

A selector key has to reach every request that takes one:

1. In `src/protocol.blood`, add it to `Selector`, `is_empty` and `show`, and to the `Click`, `Type`, `Key`, `Expect` and `Scroll` requests.
2. In `src/stage.blood`, match it in `matching` and pass it along in each case of `run`.
3. In `cli/src/main.blood`, add the flag to `Selector` and the key to `put_selector`.
4. Extend "every selector part reaches the request" in `cli/src/cli_tests.blood`, and test the matching in `src/stage_tests.blood`.
5. Add it to the selector table in `docs/protocol.md` and the list in the README.

Selectors narrow: every key given has to hold. An action needs exactly one match, and anything else is an error that lists candidates and touches nothing. Please keep it that way.

## Pull requests

- [ ] `blood check` and `blood lint` report nothing
- [ ] `blood test` and `tests/run.sh` pass
- [ ] new behaviour has a test that fails without the change
- [ ] `docs/protocol.md`, the README and the site match the code
- [ ] nothing from `build/` is committed

Keep a pull request to one change. Write the commit subject as an instruction ("Refuse empty paths") and use the body for the reason, if it is not obvious.

## Releases

For maintainers. Set the version in `package.blood`, `cli/package.blood` and the `Command` header in `cli/src/main.blood`, merge, then push a matching tag such as `v0.1.0`. The release workflow runs CI, builds and packs all six targets, and publishes them with `SHA256SUMS.txt`. Starting it by hand on a branch builds the archives without publishing.

A published release never changes, because Homebrew and Scoop pin the hashes of its files. If one is wrong, tag a new version. A run that failed before the release was published can be started again.
