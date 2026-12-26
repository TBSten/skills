---
status: Experimental
group: Kotlin ライブラリ/ツール開発
---

# ksp-plugin-setup Prompt

[日本語](./ksp-plugin-setup.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A prompt that scaffolds a complete KSP plugin (Symbol Processor) project.
The layout follows the one [cream.kt](https://github.com/TBSten/cream) arrived at after repeated improvement.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/ksp-plugin-setup/PROMPT.md and follow its instructions
```

No installation is needed. To use it repeatedly, install the skill version, [dev-ksp-plugin](../skills/dev-ksp-plugin.md), with `gh skill install tbsten/skills dev-ksp-plugin`.

## What happens

1. The AI confirms the project name, package / group ID, the first annotation name, setup scope and Kotlin/KSP versions with the user
2. The AI sparse-clones this repository and runs the skill version's [`scaffold.sh`](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/scripts). The AI never copies or substitutes by hand, so the result is the same every time
3. The AI reviews the list of placed files and the layering
4. It checks the build with `verify.sh`, records the goldens for the first time, and checks their content

The resulting project contains the following.

- The Gradle foundation (version catalog as single source of truth, `buildLogic` included build, `ksp.incremental=false`)
- The runtime module (annotation declarations only, every KMP target)
- The JVM-only ksp module (three top-level files and `feature/` `core/` `options/` `util/`. Dependencies go one way)
- The `test` module with the KSP × KMP workaround
- The kctfork + golden + Konsist test harness, and a GitHub Actions matrix CI
- Five path-scoped `.claude/rules/*.md` files that keep the layout from drifting

This prompt does not publish to Maven Central. It leaves that to [kotlin-maven-central-publish](./kotlin-maven-central-publish.md).
