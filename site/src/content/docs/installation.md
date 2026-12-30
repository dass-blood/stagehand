---
title: Installation
description: Install the client with Homebrew, Scoop or a release archive, or build it with Blood 0.0.25. Then add the library to an app.
---

You need two things: the client on your `PATH`, and the library in the app you want to test. The [quick start](../quickstart/) uses example apps that already have the library.

## Install the client

The current release is [v0.1.0](https://github.com/dass-blood/stagehand/releases/tag/v0.1.0).

On Linux and macOS, with [Homebrew](https://brew.sh/):

```sh
brew install dass-blood/tap/stagehand
```

On Windows, with [Scoop](https://scoop.sh/):

```powershell
scoop bucket add dass-blood https://github.com/dass-blood/scoop-bucket
scoop install stagehand
```

Both install the release archives below and check their hashes. Then:

```sh
stagehand --version
```

```text title="Output"
0.1.0
```

The client alone is enough to run a scenario. To build the app you test with it you need Blood 0.0.25 and Clang 16 or newer as well.

## Use a release archive

The [releases page](https://github.com/dass-blood/stagehand/releases) has the client for six platforms, with a `SHA256SUMS.txt`:

| System | Archive | Tests ran on it |
|---|---|---|
| Linux x86-64 | `stagehand-v0.1.0-linux-x86_64.tar.gz` | yes |
| Linux arm64 | `stagehand-v0.1.0-linux-arm64.tar.gz` | yes |
| macOS arm64 | `stagehand-v0.1.0-macos-arm64.tar.gz` | yes |
| macOS x86-64 | `stagehand-v0.1.0-macos-x86_64.tar.gz` | no |
| Windows x86-64 | `stagehand-v0.1.0-windows-x86_64.zip` | yes |
| Windows arm64 | `stagehand-v0.1.0-windows-arm64.zip` | no |

Each holds the program, the README, the license and `docs/protocol.md`. This fetches, checks and installs the Linux x86-64 one:

```sh
curl -fsSLO https://github.com/dass-blood/stagehand/releases/download/v0.1.0/stagehand-v0.1.0-linux-x86_64.tar.gz
curl -fsSLO https://github.com/dass-blood/stagehand/releases/download/v0.1.0/SHA256SUMS.txt
sha256sum --ignore-missing -c SHA256SUMS.txt
tar xzf stagehand-v0.1.0-linux-x86_64.tar.gz
mkdir -p ~/.local/bin
cp stagehand-v0.1.0-linux-x86_64/stagehand ~/.local/bin/
stagehand --version
```

```text title="Output"
stagehand-v0.1.0-linux-x86_64.tar.gz: OK
0.1.0
```

For another system, change the name in all of them. macOS has `shasum -a 256` in place of `sha256sum`. If the shell cannot find `stagehand`, add `~/.local/bin` to your `PATH`.

The programs are not signed or notarized, so macOS and Windows may warn about a downloaded copy. The Linux x86-64 one needs glibc 2.34 or newer.

## Build the client from source

This works wherever Blood 0.0.25 runs. Check the tools first:

```sh
blood --version
clang --version
git --version
```

You need [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) and Clang 16 or newer. CI uses Clang 19 on Linux. On Windows you also need the Visual Studio C++ build tools.

On Linux and macOS:

```sh
git clone --branch v0.1.0 https://github.com/dass-blood/stagehand
cd stagehand
blood pkg fetch
blood build stagehand.cli.main -o stagehand
mkdir -p ~/.local/bin
cp stagehand ~/.local/bin/
stagehand --version
```

```text title="Last line of output"
0.1.0
```

`blood pkg fetch` downloads the packages in `package.lock`. Blood does not do that by itself the first time.

On Windows, in a developer shell:

```powershell
git clone --branch v0.1.0 https://github.com/dass-blood/stagehand
cd stagehand
blood pkg fetch
blood build stagehand.cli.main -o stagehand.exe
.\stagehand.exe --version
```

Then move `stagehand.exe` to a directory on your `PATH`.

## Add the library to an app

In your app's `package.blood`, next to `ui`:

```rust title="package.blood"
deps: [
    Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] },
    Dep {
        name: "stagehand"
        source: .Git { url: "https://github.com/dass-blood/stagehand.git", tag: "v0.1.0" }
        caps: [.Env, .Stdio]
    },
]
```

Your package's own `caps` need `.Env` and `.Stdio` as well. Then write the lock file, which pins the commit:

```sh
blood pkg lock
```

`blood pkg add` does both steps for you:

```sh
blood pkg add github:dass-blood/stagehand --tag v0.1.0 --caps Env,Stdio
```

The library is also [listed on blood.supply](https://blood.supply/registry/#/dass-blood/stagehand), the package registry for Blood.

The app also needs a branch in `main`. [Instrumenting an app](../guides/instrument/) has the whole program.

## Uninstall

Use `brew uninstall stagehand` or `scoop uninstall stagehand`, or remove `~/.local/bin/stagehand`. Sessions leave small `.lock` and `.log` files in the [session directory](../reference/cli/#session-files), which you can delete when no session is running.

## Next

[Drive the checklist in five minutes](../quickstart/).
