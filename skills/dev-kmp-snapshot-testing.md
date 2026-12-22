# dev-kmp-snapshot-testing Skill

[日本語](./dev-kmp-snapshot-testing.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that sets up snapshot testing infrastructure for Kotlin Multiplatform + Compose projects.

## Quick Start

### 1. Install the skill:

```bash
gh skill install tbsten/skills dev-kmp-snapshot-testing
```

### 2. Ask your AI agent:

```
Set up snapshot testing infrastructure for this project.
```

## How It Installs

File placement and text substitution are done in one go by [`scripts/install.sh`](./dev-kmp-snapshot-testing/scripts/install.sh).
Required options are `--project` / `--package`; optional ones are `--module-path` / `--ui-module-path` /
`--skip-compose` / `--dry-run` / `--force`. The script is idempotent: re-running never duplicates
catalog entries or `settings.gradle.kts` includes.
It never overwrites existing files without `--force`. The result is printed as one line of JSON
(conflicts / warnings / manual follow-ups) at the end of the output.
The agent then handles the remaining project-specific work and verifies the build.
The remaining work is adding the serialization plugin classpath to build-logic, adapting `AppTheme` / `WithTestGraph`,
and aligning catalog aliases.

## What Gets Set Up

### Build Logic (Convention Plugins)

| File | Description |
|---|---|
| `convention-kmp-test.gradle.kts` | Adds Kotest, Turbine, coroutines-test to commonTest/jvmTest |
| `convention-kmp-snapshot-testing.gradle.kts` | Registers a compilation for jvmSnapshotTest and the Record/Verify/Report tasks |
| `SnapshotReportTask.kt` | Generates diff reports (JSON + Markdown + HTML) |

### Testing Modules

| Module | Components |
|---|---|
| `core/testing/snapshot` | build.gradle.kts (template), ProjectConfig, shouldMatchSnapshot, StateHolderSnapshotPbtSpec, LogicSnapshotPbtSpec, KotlinCodeFormat, PBT utilities |
| `ui/core/testing` | build.gradle.kts (template), ComposeSnapshotPbtSpec, runComposableSnapshotTest |

For both modules, the install script adds the include to `settings.gradle.kts` and appends to
the version catalog. What it appends to the version catalog (`gradle/libs.versions.toml`) is
the kotest / turbine / kotlinx-serialization / coroutines-test entries.

### Shell Scripts

| Script | Description |
|---|---|
| `tools/snapshot-diff.sh` | Orchestrator: worktree-based record → verify → report |
| `tools/snapshot-diff/step1-5` | Individual steps for the diff workflow |

## Usage After Setup

```bash
# Run snapshot diff against main branch
./tools/snapshot-diff.sh -before=main

# Fast check with fewer PBT iterations
./tools/snapshot-diff.sh -before=main -pbt-iteration=10

# Check build/snapshots/result.html for visual report
```
