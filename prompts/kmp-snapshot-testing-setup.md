---
status: Experimental
group: Kotlin / Android アプリ開発
---

# kmp-snapshot-testing-setup Prompt

[日本語](./kmp-snapshot-testing-setup.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

One-shot prompt version of the [dev-kmp-snapshot-testing skill](../skills/dev-kmp-snapshot-testing.md). It sets up snapshot testing infrastructure for Kotlin Multiplatform + Compose projects (convention plugins, Kotest PBT base classes, and snapshot-diff shell scripts) without installing the skill.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kmp-snapshot-testing-setup/PROMPT.md and follow its instructions
```

## What it does

- Sparse-clones the skills repo, then runs the bundled `scripts/install.sh` as-is
  (`--project` / `--package` required; `--module-path`, `--ui-module-path`, `--skip-compose`,
  `--dry-run`, `--force` optional). The script is idempotent (running it again gives the same result) and does the following:
  - Adds Kotest / Turbine / kotlinx-serialization / coroutines-test entries to `gradle/libs.versions.toml`
  - Copies build-logic convention plugins (`convention-kmp-test`, `convention-kmp-snapshot-testing`, `SnapshotReportTask`) with ProjectConfig FQCN / module path substituted
  - Creates the core testing module: build.gradle.kts + 26 sources (`shouldMatchSnapshot`, `StateHolderSnapshotPbtSpec`, `LogicSnapshotPbtSpec`, `KotlinCodeFormat`, PBT utilities)
  - Creates the Compose testing module: build.gradle.kts + `ComposeSnapshotPbtSpec`, `runComposableSnapshotTest`
  - Adds the `settings.gradle.kts` includes and renames packages
  - Installs shell scripts for the snapshot diff workflow (`tools/snapshot-diff.sh` and the per-step scripts)
  - Registers the `cleanSnapshotOutputDir` task in the root `build.gradle.kts`
  - Finally emits a one-line result JSON (conflicts / warnings / manual follow-ups)
- The agent then reviews the JSON and does the remaining project-specific work: adding the serialization plugin to the build-logic classpath, mapping `convention-kmp`, and adapting `AppTheme` / `WithTestGraph`. Finally it applies the plugin to target modules and verifies the build with `./gradlew compileKotlinJvm`

## Referenced files

Instead of installing the skill locally, the prompt fetches these files from GitHub:

- [skills/dev-kmp-snapshot-testing/scripts/install.sh](https://github.com/TBSten/skills/blob/main/skills/dev-kmp-snapshot-testing/scripts/install.sh) — the install script that places and substitutes everything below
- [skills/dev-kmp-snapshot-testing/example/build-logic/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/build-logic) — convention plugins and the report task
- [skills/dev-kmp-snapshot-testing/example/core-testing-snapshot/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/core-testing-snapshot) — core testing module build file template + sources (26 files)
- [skills/dev-kmp-snapshot-testing/example/ui-core-testing/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/ui-core-testing) — Compose PBT testing module build file template + sources
- [skills/dev-kmp-snapshot-testing/example/tools/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/example/tools) — snapshot-diff shell scripts
- [skills/dev-kmp-snapshot-testing/references/](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing/references) — architecture documentation

## Related

- Skill version: [skills/dev-kmp-snapshot-testing](../skills/dev-kmp-snapshot-testing.md) — install with `gh skill install tbsten/skills dev-kmp-snapshot-testing`
