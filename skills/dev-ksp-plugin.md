# dev-ksp-plugin

[日本語](./dev-ksp-plugin.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that generates a complete KSP plugin (Symbol Processor) project in the layout [cream.kt](https://github.com/TBSten/cream) arrived at in production.
It also places architecture rules in the generated project so the layout does not drift afterwards.

## Install

```bash
gh skill install tbsten/skills dev-ksp-plugin
```

A one-shot version that needs no install is available as the [`ksp-plugin-setup` prompt](../prompts/ksp-plugin-setup.md).

## Usage

Ask your AI agent:

```
Set up a KSP plugin project.
```

The agent confirms the project name, package name, first annotation name, and so on, then proceeds in this order:

1. Copies [`example/`](./dev-ksp-plugin/example/) with [`scripts/scaffold.sh`](./dev-ksp-plugin/scripts/scaffold.sh) and substitutes names and packages
2. Reviews the generated files
3. Runs the ksp tests, goldens, `jvmTest`, ktlint, and `apiCheck` with [`scripts/verify.sh`](./dev-ksp-plugin/scripts/verify.sh)
4. Checks the content of the first recorded goldens and the public API dump (`api/*.api`)

## What gets generated

Three modules (runtime / ksp / test) plus `buildLogic/` (an included build) that shares the build setup.

| Module | Description |
|---|---|
| `<project-name>-runtime/` | Annotation declarations **only** (zero runtime logic), so it targets every Kotlin platform. Published |
| `<project-name>-ksp/` | The processor. JVM only (a KSP limitation), written with context parameters. Published |
| `test/` | KMP integration tests: applies the processor for real and verifies generated code behaviour on every target |
| `buildLogic/` | An included build sharing the root version catalog, with the `buildLogic.lint` and `buildLogic.publish` conventions |

You also get the following:

- **Processor layers** — Under the three root files (`SymbolProcessor` / `Provider` / `ProcessContext`) sit four layers: feature / core / options / util. Dependencies run one way: `feature → core → util`
- **Test harness** — kctfork end-to-end tests with real compilation, and goldens that bundle input and output into one Markdown file. It also has snapshots per option combination and Konsist checks on layer dependencies
- **Build and CI** — A version catalog (Kotlin 2.4 / KSP 2.3 / AGP 9) and binary-compatibility-validator to freeze the public API. It also has a GitHub Actions matrix CI and publishing triggered by GitHub Releases
- **Rule files** — Five files in the generated project's `.claude/rules/`. They are paired with the Konsist tests, so change the tests in the same commit when you change the dependency rules

The role of each file and the design decisions are in [`references/`](./dev-ksp-plugin/references/).

## Prerequisites

- A Gradle wrapper (create one first with `gradle wrapper` if missing)
- The Android SDK location (`ANDROID_HOME` or `sdk.dir` in `local.properties`). If missing, [`scripts/verify.sh`](./dev-ksp-plugin/scripts/verify.sh) stops with a fix
- The full Maven Central setup (GPG, secrets, Sonatype) is out of scope. Use [`kotlin-maven-central-publish`](./kotlin-maven-central-publish.md)
- For a Kotlin **compiler** plugin (FIR/IR) rather than a symbol processor, use [`kotlin-compiler-plugin`](./kotlin-compiler-plugin.md)
