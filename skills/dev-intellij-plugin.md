# dev-intellij-plugin

[日本語](./dev-intellij-plugin.ja.md)

A reference that lets an agent implement and verify IntelliJ Platform / Android Studio plugins with almost no human help.
It ships a working scaffold and shows how to check correctness and appearance without launching the IDE.

## Install

```sh
gh skill install tbsten/skills dev-intellij-plugin
```

## Usage

Ask your AI agent for what you want to build, or describe where you are stuck.

```
I want to build an IntelliJ plugin. Start from the scaffold
Build a tool window with Jewel/Compose
The Analysis API won't run in tests
Check the look with renderComposeScene and set up a VRT golden
```

For a new plugin, the agent generates the base from the bundled [`example/`](./dev-intellij-plugin/example/) with [`scripts/scaffold.sh`](./dev-intellij-plugin/scripts/scaffold.sh) and checks the build with [`scripts/verify.sh`](./dev-intellij-plugin/scripts/verify.sh).

## What it does

1. **Wire the build** — Wire intellijPlatform (v2), bundled Kotlin, Jewel, Compose, K2, and since-until until `buildPlugin` and `runIde` pass
2. **Write functional tests** — Test annotation analysis via the Analysis API (K2) headlessly on `BasePlatformTestCase`
3. **Check appearance** — Render Jewel/Compose UI to PNG with `renderComposeScene` and catch visual breakage by comparing against a VRT golden
4. **Integrate into the IDE** — Wire the tool window (`addComposeTab`), gutter line markers, editor following, node-to-source navigation, and PSI insertion (code generation)
5. **Add Driver smoke** — Run a minimal real-IDE E2E smoke at periodic checkpoints

## How verification works

For IDE plugins, it is hard to see any way to check your work other than "install into the IDE and click around".
This skill splits verification into 6 channels and anchors every iteration on these two:

- **Correctness** — headless functional tests (`BasePlatformTestCase` + Kotlin Analysis API)
- **Appearance** — the agent looks at PNGs rendered headlessly (`renderComposeScene` + standalone Jewel)

Checks that launch a real IDE (Driver, a physical Android Studio) run only at periodic checkpoints, not every time.
The list of all 6 channels is in [`SKILL.md`](./dev-intellij-plugin/SKILL.md).

## Bundled files

| File | Description |
|---|---|
| [`example/`](./dev-intellij-plugin/example/) | A working scaffold (build wiring, plugin.xml, Compose tool window, preview, AA test harness, starter tests) |
| [`scripts/scaffold.sh`](./dev-intellij-plugin/scripts/scaffold.sh) | Generates a new plugin module from [`example/`](./dev-intellij-plugin/example/). Never overwrites existing files without `--force` |
| [`scripts/verify.sh`](./dev-intellij-plugin/scripts/verify.sh) | Runs `buildPlugin` → `test` → preview checks on the generated module in a fixed order |
| [`references/`](./dev-intellij-plugin/references/) | Guides for build wiring, functional tests, headless preview, IDE integration, Driver smoke, and traps |

Traps (such as the build-number mismatch between Android Studio and IntelliJ) are collected in [`references/gotchas.md`](./dev-intellij-plugin/references/gotchas.md).

## Prerequisites

- A Kotlin project and the IntelliJ Platform Gradle Plugin (v2)
- Target IDE: verified against IntelliJ Platform 2026.1 (build 261); adjust versions to your own target IDE
- For Jewel/Compose UI: JBR 21 / Compose Desktop / Skiko / standalone Jewel
- For the Analysis API: K2 enabled (`idea.kotlin.plugin.use.k2` + `supportsKotlinPluginMode supportsK2="true"`)
- Optional: JetBrains MCP (useful for fact-checking via `get_file_problems`, etc.)
