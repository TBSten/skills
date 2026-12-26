---
status: Experimental
group: Kotlin / Android アプリ開発
---

# kmp-snapshot-testing-setup Prompt

[日本語](./kmp-snapshot-testing-setup.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A one-shot prompt that sets up snapshot testing infrastructure in Kotlin Multiplatform + Compose projects.
It places convention plugins, Kotest PBT base classes, and shell scripts for checking snapshot diffs in one go.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kmp-snapshot-testing-setup/PROMPT.md and follow its instructions
```

No install is needed. To use it repeatedly, install the skill version [dev-kmp-snapshot-testing](../skills/dev-kmp-snapshot-testing.md) with `gh skill install tbsten/skills dev-kmp-snapshot-testing`.
If your project does not use Compose, tell the agent so and it skips the Compose module.

## What happens

1. Sparse-clones the skills repo and runs the bundled [`install.sh`](https://github.com/TBSten/skills/blob/main/skills/dev-kmp-snapshot-testing/scripts/install.sh). The script places the following (running it again gives the same result)
   - Kotest / Turbine / kotlinx-serialization / coroutines-test entries in `gradle/libs.versions.toml`
   - build-logic convention plugins
   - The core testing module and the Compose testing module
   - Shell scripts for checking snapshot diffs (`tools/snapshot-diff.sh` and others)
2. The agent reviews the script's result and does the remaining project-specific adjustments (build-logic classpath, `AppTheme` / `WithTestGraph`, etc.)
3. Applies the plugin to the target modules and verifies the build with `./gradlew compileKotlinJvm`

The content of the placed files is in [`skills/dev-kmp-snapshot-testing/`](https://github.com/TBSten/skills/tree/main/skills/dev-kmp-snapshot-testing).

## Prerequisites

- A build-logic (or buildSrc) exists. If not, set up build-logic before running this prompt
- Existing files are not overwritten; they are reported as conflicts
