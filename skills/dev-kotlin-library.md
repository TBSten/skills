# dev-kotlin-library Skill

[日本語](./dev-kotlin-library.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that boots up a plain Kotlin / Kotlin Multiplatform library project.
It generates convention plugins, binary compatibility checks, Maven Central publishing, a docs site and CI, and verifies that the project builds, tests and publishes locally.

## Install

```bash
gh skill install tbsten/skills dev-kotlin-library
```

## Usage

```
Create a new Kotlin Multiplatform library.
```

The skill confirms the name, package, targets and what to include (integrationTest / docs site / CI and so on) one by one, then generates the project.
Generation is done by [`scripts/scaffold.sh`](./dev-kotlin-library/scripts/scaffold.sh) and build checks by [`scripts/verify.sh`](./dev-kotlin-library/scripts/verify.sh), so the same inputs always give the same result.

Choose one of three target sets.

| `--targets` | Targets |
|---|---|
| `standard` (default) | android / jvm / js / wasmJs / iosArm64 / iosSimulatorArm64 |
| `full` | standard + macOS / watchOS / tvOS / Linux / Windows / androidNative / wasmWasi |
| `jvm` | `kotlin("jvm")` only. No Android / Apple configuration or CI jobs are generated |

## What Gets Generated

| Path | Description |
|---|---|
| `<name>-core/` | The first library module: `explicitApi()`, opt-in markers, a sample API and a kotest spec |
| `build-logic/` | Included build with convention plugins `<name>.kmp` / `.jvm` / `.publish` / `.lint` / `.test` |
| `integrationTest/` | A standalone Gradle build that depends on the library through its Maven coordinates and runs against the local sources (optional) |
| `docs/` | Astro Starlight site (en / ja) with the Dokka API reference (optional) |
| `.github/workflows/` | `ci.yml`, `publish.yml`, `docs.yml`, `clear-ci-cache.yml` (optional) |
| `README.md` / `README.ja.md` / `CLAUDE.md` / `.claude/rules/` | Project docs and conventions for humans and agents |
| `.claude/skills/` | `bump-library-version` / `release-note` / `verify-changes` (optional) |

<details><summary>Build, quality and CI details</summary>

- **Version catalog** — The single source of truth, including the library's own version and build constants
- **kotest** — FreeSpec specs in `commonTest`, run on every target
- **binary-compatibility-validator** — `apiDump` / `apiCheck`, with klib validation for KMP
- **ktlint** — Rules live in `.editorconfig`
- **vanniktech maven-publish** — Derives coordinates from the project path. Signing is skipped for `publishToMavenLocal`
- **`ci.yml`** — Runs lint / api check / per-platform tests / publish dry run / integration test / docs build in parallel
- **`publish.yml`** — Starts on GitHub Release `published`. Checks that the tag matches the catalog version, then publishes to Maven Central
- **`docs.yml`** — Builds Dokka + Starlight and deploys to GitHub Pages

[`references/techniques.md`](./dev-kotlin-library/references/techniques.md) records which library each technique came from and why it was added.

</details>

## Prerequisites and Limitations

- On macOS, Apple targets are enabled only when Xcode is installed. `-PenableAppleTargets=true` / `-PdisableAppleTargets=true` override it
- Consumers need Kotlin 2.2+ on JVM / Android, and the Kotlin version the library was built with on JS / Wasm / Native
- This skill only builds the foundation of a plain library. Leave the following to dedicated skills (each can be used on top of a project generated here)
  - [`dev-ksp-plugin`](./dev-ksp-plugin.md) — KSP symbol processors
  - [`kotlin-compiler-plugin`](./kotlin-compiler-plugin.md) — Kotlin compiler plugins
  - [`dev-kmp-snapshot-testing`](./dev-kmp-snapshot-testing.md) — snapshot and property-based testing
  - [`kotlin-maven-central-publish`](./kotlin-maven-central-publish.md) — GPG keys and GitHub Secrets for publishing
  - [`dev-intellij-plugin`](./dev-intellij-plugin.md) — IntelliJ plugins
