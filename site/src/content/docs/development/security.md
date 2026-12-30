---
title: Security and license
description: How to report a vulnerability in private, which protections stagehand means to hold, and the MIT license.
---

## Report a vulnerability

Please do not put the details in a public issue.

Open the repository's [Security tab](https://github.com/dass-blood/stagehand/security) and choose "Report a vulnerability". If that button is not there, open an issue that only says you have a security report. A maintainer will arrange a private place for it.

Say which version and system you used, what an attacker needs to start with, and what they get. A scenario file or a short list of commands helps.

Fixes go into the latest release and `main`. Older versions do not get them.

## What is meant to hold

- **Another user on the machine cannot drive your session.** On Linux and macOS the directory of the Unix socket keeps them out: stagehand only uses one that belongs to you and that nobody else can open. On Windows, and with `STAGEHAND_TCP=1`, a random token does. The file that holds it is as private as its directory.
- **A session name cannot reach files outside the session directory.**
- **A scenario file or a reply from the app cannot make the client run another program**, or write outside the session directory and the `--record` file.

## What is not

`stagehand` starts the program you name and passes it your input. It cannot protect you from an app you do not trust.

An app built with the library serves the protocol to whoever starts it with `STAGEHAND=1`, over its own stdin and stdout. It opens no port or socket. Whoever can start the app that way could start it normally as well.

Problems in Blood, its `std` or `pkg/ui` belong with [Blood](https://github.com/anomalyco/blood).

[SECURITY.md](https://github.com/dass-blood/stagehand/blob/main/SECURITY.md) is the policy itself.

## License

stagehand is available under the [MIT License](https://github.com/dass-blood/stagehand/blob/main/LICENSE), copyright 2026 Jacer Omri. You can use, change and redistribute it, also in closed products, if you keep the copyright notice and the license text.
