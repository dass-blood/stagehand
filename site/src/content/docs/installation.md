---
title: Installation
description: Build the client with Blood 0.0.25 or unpack an archive for one of six platforms, then add the library to an app.
---

You need two things: the client on your `PATH`, and the library in the app you want to test. The [quick start](../quickstart/) uses example apps that already have the library.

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
git clone https://github.com/dass-blood/stagehand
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

`blood pkg fetch` downloads the packages in `package.lock`. Blood does not do that by itself the first time. If the shell cannot find `stagehand`, add `~/.local/bin` to your `PATH`.

On Windows, in a developer shell:

```powershell
git clone https://github.com/dass-blood/stagehand
cd stagehand
blood pkg fetch
blood build stagehand.cli.main -o stagehand.exe
.\stagehand.exe --version
```

Then move `stagehand.exe` to a directory on your `PATH`.

## Use a built archive

The release workflow builds the client for six platforms:

| System | Archive | Tests ran on it |
|---|---|---|
| Linux x86-64 | `stagehand-VERSION-linux-x86_64.tar.gz` | yes |
| Linux arm64 | `stagehand-VERSION-linux-arm64.tar.gz` | yes |
| macOS arm64 | `stagehand-VERSION-macos-arm64.tar.gz` | yes |
| macOS x86-64 | `stagehand-VERSION-macos-x86_64.tar.gz` | no |
| Windows x86-64 | `stagehand-VERSION-windows-x86_64.zip` | yes |
| Windows arm64 | `stagehand-VERSION-windows-arm64.zip` | no |

Each holds the program, the README, the license and `docs/protocol.md`. Tagged versions go on the [releases page](https://github.com/dass-blood/stagehand/releases) with a `SHA256SUMS.txt`.

:::note[No tagged version yet]
On 29 December 2026 the releases page is empty. The same six archives are attached to a [run of the release workflow](https://github.com/dass-blood/stagehand/actions/runs/52443047486) on `main`, with `main` as their `VERSION`. GitHub keeps them until 29 March 2027 and only gives them to signed-in users.
:::

With the [GitHub CLI](https://cli.github.com/) signed in, this fetches, checks and installs the Linux x86-64 one:

```sh
gh run download 52443047486 -R dass-blood/stagehand -n stagehand-main-linux-x86_64
gh run download 52443047486 -R dass-blood/stagehand -n SHA256SUMS
sha256sum -c --ignore-missing SHA256SUMS.txt
tar xzf stagehand-main-linux-x86_64.tar.gz
mkdir -p ~/.local/bin
cp stagehand-main-linux-x86_64/stagehand ~/.local/bin/
stagehand --version
```

```text title="Output"
stagehand-main-linux-x86_64.tar.gz: OK
0.1.0
```

For another system, change the name in all of them. The programs are not signed or notarized, so macOS and Windows may warn about a downloaded copy. The Linux x86-64 one needs glibc 2.34 or newer.

## Add the library to an app

In your app's `package.blood`, next to `ui`:

```rust title="package.blood"
deps: [
    Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] },
    Dep {
        name: "stagehand"
        source: .Git { url: "https://github.com/dass-blood/stagehand.git", branch: "main" }
        caps: [.Env, .Stdio]
    },
]
```

Your package's own `caps` need `.Env` and `.Stdio` as well. Then write the lock file, which pins the commit:

```sh
blood pkg lock
```

The app also needs a branch in `main`. [Instrumenting an app](../guides/instrument/) has the whole program.

## Uninstall

Remove `~/.local/bin/stagehand`. Sessions leave small `.lock` and `.log` files in the [session directory](../reference/cli/#session-files), which you can delete when no session is running.

## Next

[Drive the checklist in five minutes](../quickstart/).
