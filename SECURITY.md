# Security

## Supported versions

Fixes go into the latest release and `main`. Older versions do not get them.

## Reporting a problem

Please do not put the details in a public issue.

Open the repository's [Security tab](https://github.com/dass-blood/stagehand/security) and choose "Report a vulnerability". If that button is not there, open an issue that only says you have a security report, and a maintainer will arrange a private place for it.

Say which version and system you used, what an attacker needs to start with, and what they get. A scenario file or a short list of commands helps.

## What counts

`stagehand` starts the program you name and passes it your input, so running an app you do not trust is not something it can protect you from. These are the parts meant to hold:

- Another user on the machine cannot drive your session. On Linux and macOS the Unix socket's directory keeps them out: `stagehand` only uses one that belongs to you and that nobody else can open. On Windows, and with `STAGEHAND_TCP=1`, a random token does, and the file that holds it is as private as its directory.
- A session name cannot reach files outside the session directory.
- A scenario file, or a reply from the app, cannot make the client run another program, or write outside the session directory and the `--record` file.

An app built with the library serves the protocol to whoever starts it with `STAGEHAND=1`, over its own stdin and stdout. It opens no port or socket itself.

Problems in Blood, its `std` or `pkg/ui` belong with [Blood](https://github.com/anomalyco/blood).

## The app's environment

The app gets the environment `stagehand` was started with, plus `STAGEHAND=1`, as it would from a shell. `child_env` in [`cli/src/app.blood`](cli/src/app.blood) builds that list, because Blood 0.0.25 can pass a child the whole environment or a replacement, but cannot add one variable. The list goes to `spawn_io` and nowhere else: the client does not log it, record it or send it over a session's socket. What the app does with its environment is up to the app.

Blood Scanner 0.16 reports this as "The full environment may reach the network", from `child_env` to the `quit` request in `App.stop`. That is a false positive. `App.request` writes one line of JSON to the app's stdin pipe and is not a network call.
