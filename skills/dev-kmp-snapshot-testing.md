# dev-kmp-snapshot-testing Skill

[日本語](./dev-kmp-snapshot-testing.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that sets up snapshot testing infrastructure for Kotlin Multiplatform + Compose projects.
Once it is in place, you can see snapshot diffs against main or another branch in an HTML report.

## Install

```bash
gh skill install tbsten/skills dev-kmp-snapshot-testing
```

## Usage

Ask your AI agent:

```
Set up snapshot testing infrastructure for this project.
```

## What happens

[`scripts/install.sh`](./dev-kmp-snapshot-testing/scripts/install.sh) does file placement and text substitution in one go.
The agent then handles the remaining project-specific work (adding the serialization plugin classpath to build-logic, adapting `AppTheme` / `WithTestGraph`, aligning catalog aliases) and verifies the build.

### What gets added

| Kind | File or module | Content |
|---|---|---|
| Convention plugin | `convention-kmp-test.gradle.kts` | Adds Kotest, Turbine, coroutines-test to commonTest/jvmTest |
| Convention plugin | `convention-kmp-snapshot-testing.gradle.kts` | Registers a compilation for jvmSnapshotTest and the Record/Verify/Report tasks |
| Convention plugin | `SnapshotReportTask.kt` | Generates diff reports (JSON + Markdown + HTML) |
| Testing module | `core/testing/snapshot` | ProjectConfig, shouldMatchSnapshot, StateHolderSnapshotPbtSpec, LogicSnapshotPbtSpec, KotlinCodeFormat, PBT utilities |
| Testing module | `ui/core/testing` | ComposeSnapshotPbtSpec, runComposableSnapshotTest |
| Shell script | `tools/snapshot-diff.sh` | Runs worktree-based record → verify → report (each step is in `tools/snapshot-diff/step1-5`) |

Both testing modules are included in `settings.gradle.kts`.
The kotest / turbine / kotlinx-serialization / coroutines-test entries are added to the version catalog (`gradle/libs.versions.toml`).

### Usage after setup

```bash
# Run snapshot diff against main branch
./tools/snapshot-diff.sh -before=main

# Fast check with fewer PBT iterations
./tools/snapshot-diff.sh -before=main -pbt-iteration=10

# Check build/snapshots/result.html for visual report
```

## Requirements and limitations

- The install script is idempotent: re-running never duplicates catalog entries or `settings.gradle.kts` includes
- Existing files are never overwritten (only with `--force`)
