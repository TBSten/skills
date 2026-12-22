---
status: Experimental
group: Kotlin / Android アプリ開発
dev-kotlin-android-app: always
dev-kotlin-android-app-requires: kmp
---

# kmp-snapshot-testing

[日本語](./kmp-snapshot-testing.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A Claude Code rule for snapshot property-based testing (PBT) in Kotlin Multiplatform projects using Kotest and Turbine.
When Claude Code touches snapshot tests, it makes Claude Code read the testing documentation first and write tests from templates.

## Installation

```bash
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-snapshot-testing
```

## Usage

No special request is needed. Ask for snapshot tests to be added or changed as usual.

## What happens

Before changing files under the following paths, Claude Code reads the testing documentation ([`docs/test/`](./kmp-snapshot-testing/docs/test/)).

- `**/jvmSnapshotTest/**/*.kt` (snapshot tests)
- `core/testing/**/*.kt` (core test infrastructure)
- `ui/core/testing/**/*.kt` (UI test infrastructure)

New tests are not written from scratch. Claude Code copies a skeleton from [`docs/test/templates/`](./kmp-snapshot-testing/docs/test/templates/) and fills in the TODOs.
There are three skeletons: for a StateHolder / ViewModel, for logic and functions, and for Compose UI.

Installing places `.claude/rules/kmp-snapshot-testing.md` (the rule itself) and the documents and skeletons above in your project.

## Requirements and notes

- Re-running the installer overwrites the installed files. If you edited the testing documentation or the skeletons, those changes are lost too
- If your project does not have snapshot testing infrastructure yet, set it up first with the `dev-kmp-snapshot-testing` skill

```bash
gh skill install tbsten/skills dev-kmp-snapshot-testing
```
