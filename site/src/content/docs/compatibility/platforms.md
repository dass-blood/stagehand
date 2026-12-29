---
title: Platform support
description: Which systems run the full test suite, which are only cross-compiled, and why Windows arm64 gets the client alone.
---

The full test suite runs natively on four systems. Two more are cross-compiled, and no tests run on them.

## Evidence from 29 December 2026

From the [CI run](https://github.com/dass-blood/stagehand/actions/runs/52441221188) for commit [61d36a2](https://github.com/dass-blood/stagehand/commit/61d36a2f61705ed141ea9bca75189c5ab313805a), with Blood 0.0.25:

| System | Client | Library and apps | What CI does |
|---|---|---|---|
| Linux x86-64 | tested | tested | full suite, natively |
| Linux arm64 | tested | tested | full suite, natively |
| macOS arm64 | tested | tested | full suite, natively |
| Windows x86-64 | tested | tested | full suite, natively |
| macOS x86-64 | links | links | builds the client and the counter, and checks that both are x86-64. Starts the client with `--help` if the runner has Rosetta |
| Windows arm64 | links | does not build | builds the client and checks that it is for arm64 |

"Tested" means `blood check`, `blood lint`, the unit tests and the end-to-end tests. "Links" means nothing more than that. Treat those programs as untested.

Other systems, such as FreeBSD or Linux with musl, have not been tried.

## Windows arm64

Blood 0.0.25 cannot compile `pkg/ui` for Windows arm64. It forbids inline assembly in the C code of downloaded packages, and the `intrin.h` that `pkg/ui` gets through `windows.h` has some. So the client builds, but there is no native app for it to drive.

## What Blood itself supports

Blood calls both Windows targets experimental. It has no release that runs on macOS x86-64 or Windows arm64, and only compiles for them. A problem there may come from Blood. [Compare without stagehand](https://github.com/anomalyco/blood/issues) before you report it.

## Differences between systems

| | Linux and macOS | Windows |
|---|---|---|
| Session | Unix socket | TCP port on `127.0.0.1`, with a token |
| Kept private by | permissions of the socket and its directory | the token file in your profile |
| Shared libraries | on Linux, Wayland, X11 and font libraries if their development packages were installed at build time | |

The released Linux x86-64 client needs glibc 2.34 or newer. The archives are built for generic CPUs. If you build it yourself, Blood targets x86-64 CPUs with AVX2 unless you set `BLOOD_CPU=generic`.

## Next

[Which Blood versions work](../blood/), and the [known limitations](../limits/).
