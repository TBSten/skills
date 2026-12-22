---
status: Experimental
group: Kotlin / Android アプリ開発
dev-kotlin-android-app: always
dev-kotlin-android-app-requires: kmp
---

# kmp-snapshot-testing Rule

[日本語](./kmp-snapshot-testing.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) rule for snapshot property-based testing (PBT) in Kotlin Multiplatform projects using Kotest and Turbine.

## Quick Start

### 1. Install the rule:

```bash
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-snapshot-testing
```

### 2. Start coding:

When Claude Code modifies snapshot test code or test infrastructure, it automatically reads the testing documentation before starting the work.

## What it does

This is a **path-triggered rule** that only applies when files under certain paths are touched. It tells Claude Code to read the testing documentation before modifying files under the following paths.

| Path pattern | Description |
|---|---|
| `**/jvmSnapshotTest/**/*.kt` | Snapshot test files |
| `core/testing/**/*.kt` | Core test infrastructure |
| `ui/core/testing/**/*.kt` | UI test infrastructure |

### Test skeleton templates

New tests are not written from scratch by the AI. Copy a skeleton from [`docs/test/templates/`](./kmp-snapshot-testing/docs/test/templates/) and fill in the TODOs.

| Template | For |
|---|---|
| `templates/__Target__PbtSnapshotTest.kt` | StateHolder / ViewModel PBT snapshot tests |
| `templates/__Target__LogicPbtSnapshotTest.kt` | Logic / function PBT snapshot tests |
| `templates/__Target__ComposeSnapshotPbt.kt` | Compose UI PBT snapshot tests |

## Installed files

| File | Description |
|---|---|
| `.claude/rules/kmp-snapshot-testing.md` | Rule definition (path-triggered) |
| [`docs/test/README.md`](./kmp-snapshot-testing/docs/test/README.md) | Testing strategy overview |
| [`docs/test/snapshot-test.md`](./kmp-snapshot-testing/docs/test/snapshot-test.md) | Snapshot PBT testing guide (state holders, logic) |
| [`docs/test/compose-snapshot-test.md`](./kmp-snapshot-testing/docs/test/compose-snapshot-test.md) | Compose UI snapshot testing guide |
| `docs/test/templates/*.kt` | Test skeleton templates (copy & fill the TODOs) |

> **Note:** Re-running the installer overwrites the installed files. If you edited anything under [`docs/test/`](./kmp-snapshot-testing/docs/test/), those changes are lost too.

## Related

If your project doesn't have snapshot testing infrastructure yet, set it up with the `dev-kmp-snapshot-testing` skill.

```bash
gh skill install tbsten/skills dev-kmp-snapshot-testing
```
