---
title: Blood versions
description: stagehand 0.1.0 is tested with Blood 0.0.25 only. What to expect when you upgrade, and how to check.
---

stagehand 0.1.0 is built and tested with **Blood 0.0.25**. No other version is tested.

| Blood | State on 29 December 2026 |
|---|---|
| 0.0.24 and older | not tested |
| 0.0.25 | the full suite passes on [four systems](../platforms/) |
| 0.0.26 | released on 28 December 2026, not tested |

`workspace.blood` names 0.0.25 as the toolchain, and `package.lock` pins `pkg/ui` to the commit of its v0.0.25 tag.

## Why the version matters

Blood is pre-alpha, and `pkg/ui` changes between releases. The library reads `ui.Scene` and its accessibility tree directly. A change to either can stop it from compiling, or change what the tree looks like.

The client only uses Blood's `std` and talks to the app over the protocol. One built with 0.0.25 should be able to drive an app built with something else, as long as both speak protocol version 1. No test covers that.

## Before you upgrade Blood

1. Look for a stagehand release or commit that names the new version.
2. Update the dependency: `blood pkg update` in your app.
3. Run `blood check` in your app.
4. Replay your scenarios. A role, name or path that changed shows up as `no_match`, with the nearest nodes listed.

[lookback](https://dass-blood.github.io/lookback/) lists measured bugs for each Blood release, which helps you decide whether to move at all.

## stagehand's own versions

| Number | Now | Changes when |
|---|---|---|
| Package | 0.1.0 | there is a release |
| Protocol | 1 | an existing client would stop working or mean something else |
| Scenario file | 1 | an existing file would |

The client refuses an app that speaks another protocol version:

```text
launch_failed: the app speaks protocol 2, this client speaks 1
```
