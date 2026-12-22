# intellij-plugin-dev

[日本語](./intellij-plugin-dev.ja.md)

A reference of tools and workflow for developing IntelliJ Platform / Android Studio plugins with minimal human effort, agent-driven. It collects what was learned from building a plugin with a Jewel/Compose tool window, a Kotlin Analysis API frontend, and gutter line markers.

## Core idea

With IDE plugins it is unclear whether any verification exists beyond "install into the IDE and click around by hand", so the first risk is whether you can build a feedback loop at all. This skill splits verification into **6 channels** and anchors on these two:

- **Correctness = headless functional tests** (`BasePlatformTestCase` + Kotlin Analysis API)
- **Appearance = headless PNG self-review** (`renderComposeScene` + standalone Jewel)

Checks that launch a real IDE (Driver / a physical Android Studio) run only at periodic checkpoints, not on every iteration. This lets an agent run most of implement → verify → fix without a human in the loop.

## What it does

1. **Wire the build** — `intellijPlatform` (v2) / bundled Kotlin (AA), Jewel, Compose, Skiko / JBR21 / K2 / since-until, up to passing `compileKotlin`, `buildPlugin`, `runIde`. A working scaffold ships as [`example/`](./intellij-plugin-dev/example/), generated into your repo by [`scripts/scaffold.sh`](./intellij-plugin-dev/scripts/scaffold.sh)
2. **Write functional tests** — Test an annotation-analyzing frontend (Analysis API / K2) headlessly on `BasePlatformTestCase`: resolving generic-annotation type arguments, annotation-stub fixtures, and suppressing unrelated logged errors
3. **Check appearance headlessly** — Render Jewel/Compose UI to PNG with `renderComposeScene` and detect visual regressions by comparing against a VRT golden (includes the transparent-corner check, managed clean, and machine-decidable gates)
4. **Integrate into the IDE** — Wire the tool window (`addComposeTab`), gutter line markers, editor following, node→source navigation, and PSI insertion (code generation), while avoiding the lifecycle and performance traps
5. **Add Driver smoke** — Add a minimal real-IDE E2E smoke to a periodic checkpoint, and inspect the UI tree (locators)

## When to use

- Starting a new IntelliJ / Android Studio plugin
- Implementing a Jewel/Compose tool window or gutter line markers
- Stuck on "the Analysis API won't run in tests" or "I can't get the annotation's type argument"
- Verifying UI appearance without launching the IDE / setting up a VRT golden
- Wiring editor following, node→source navigation, or PSI insertion (code generation)
- Adding a real-IDE Driver smoke test
- Hitting platform-specific traps such as the build-number mismatch between Android Studio and IntelliJ

## How it works

1. **Step 1**: Read the core-idea section of SKILL.md and confirm the plan: split verification into 6 channels and rely on two anchors (functional tests / PNG review)
2. **Step 2**: Generate the plugin module from the bundled [`example/`](./intellij-plugin-dev/example/) with [`scripts/scaffold.sh`](./intellij-plugin-dev/scripts/scaffold.sh) and check the build with `scripts/verify.sh --fresh` (run both as-is — don't re-implement them), then read [`references/setup/`](./intellij-plugin-dev/references/setup/) (basics → preview → snapshot) as the design commentary
3. **Step 3**: Open the usage reference for what you're implementing (functional tests = `analysis-api-testing.md` / appearance = `headless-preview.md` / IDE integration = `ide-integration.md`)
4. **Step 4**: Check interaction and timing that headless runs can't cover with the Driver smoke from `driver-smoke.md`, at periodic checkpoints
5. **Step 5**: On Compose Desktop / IntelliJ-specific traps, jump from the index in `gotchas.md` to its primary entry

## Bundled references

| File | Description |
|---|---|
| [`example/`](./intellij-plugin-dev/example/) | A working scaffold (`com.example.intellijplugindev`, independent Gradle build) that bundles the reference snippets into one consistent project: build wiring, plugin.xml, Compose tool window + shared Composable, `PreviewMain.kt`/`PreviewChecks.kt`, the AA test harness, and starter tests (tool window registration via `ToolWindowEP.EP_NAME`, a minimal AA smoke test, preview gates). The SSoT for the code fragments |
| [`scripts/scaffold.sh`](./intellij-plugin-dev/scripts/scaffold.sh) | Generates a new plugin module from [`example/`](./intellij-plugin-dev/example/) (`--dest` / `--package` / `--plugin-id` / `--plugin-name`, optional `--tool-window-id` / `--vendor`, plus `--dry-run` / `--force`). `rootProject.name` comes from the `--dest` directory name. Also writes a `.gitignore` unless one exists. Generated comments are in English and self-contained. Idempotent (no overwrite without `--force`); prints a trailing one-line JSON result. Run it with `bash` |
| [`scripts/verify.sh`](./intellij-plugin-dev/scripts/verify.sh) | Build check of the generated module in a fixed order: `buildPlugin` → `test` → `updatePreview` (only with `--fresh`, which creates or refreshes the golden) → `verifyPreview` → `verifyPlugin` (only with `--with-verify-plugin`, since it downloads IDEs). `--only` / `--skip` / `--gradle-args`. Stops with a fix when the Gradle wrapper is missing. Logs go to `<project>/.local/tmp/<time>-<label>.log`; prints a trailing one-line JSON result |
| [`references/setup/basics.md`](./intellij-plugin-dev/references/setup/basics.md) | Base build wiring (intellijPlatform / SDK 261 / bundled Kotlin(AA), Jewel, Compose, Skiko / JBR21 / K2 / since-until). Unified-distribution trap; not bundling stdlib |
| [`references/setup/preview.md`](./intellij-plugin-dev/references/setup/preview.md) | Build wiring to bake preview PNGs (shared source set / standalone Jewel & Compose Desktop / `:icons` / `updatePreview`·`verifyPreview` tasks) |
| [`references/setup/snapshot.md`](./intellij-plugin-dev/references/setup/snapshot.md) | VRT golden wiring (`snapshots/preview` location / update=sync·verify=compare / alpha=255·managed-clean gates / CI gate) |
| [`references/analysis-api-testing.md`](./intellij-plugin-dev/references/analysis-api-testing.md) | Functional tests that analyze annotations via the AA. Resolving generic-annotation type args / annotation-stub fixtures / suppressing unrelated logged errors / resilience to broken code |
| [`references/headless-preview.md`](./intellij-plugin-dev/references/headless-preview.md) | `renderComposeScene` + standalone Jewel + VRT golden. Recommended workflow (baseline → verify → review → human sign-off) and automated gates |
| [`references/ide-integration.md`](./intellij-plugin-dev/references/ide-integration.md) | tool window / `addComposeTab` / gutter line markers / editor following / navigation / PSI insertion / lifecycle (stale race, dumb mode) / performance (backgrounding, cancellation, the `runCatching` trap) |
| [`references/driver-smoke.md`](./intellij-plugin-dev/references/driver-smoke.md) | Real-IDE Driver smoke. Two-layer setup (thick functional tests + thin Driver) / inspecting the UI tree (locators) / internal debug AnActions |
| [`references/gotchas.md`](./intellij-plugin-dev/references/gotchas.md) | Compose Desktop / IntelliJ-specific traps (trackpad pinch not delivered, AS vs IDEA build-number mismatch, rejected rendering approaches, Japanese text in headless previews, golden snapshots across OSes on CI, classpath/sandbox leftovers) and an index to each trap |

## Prerequisites

- A Kotlin project and the IntelliJ Platform Gradle Plugin (v2)
- Target IDE: verified against IntelliJ Platform 2026.1 (build 261); adjust versions to your own target IDE
- For Jewel/Compose UI: JBR 21 / Compose Desktop / Skiko / standalone Jewel
- For the Analysis API: K2 enabled (`idea.kotlin.plugin.use.k2` + `supportsKotlinPluginMode supportsK2="true"`)
- Optional: JetBrains MCP (useful for fact-checking via `get_file_problems`, etc.)

## Install

```sh
gh skill install tbsten/skills intellij-plugin-dev
```
