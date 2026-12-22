---
status: Experimental
group: Kotlin ライブラリ/ツール開発
---

# ksp-plugin-setup Prompt

[日本語](./ksp-plugin-setup.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A prompt version of the [dev-ksp-plugin skill](../skills/dev-ksp-plugin.md) that you can use once without installing it.
It scaffolds a complete KSP plugin (Symbol Processor) project.
The layout follows the one [cream.kt](https://github.com/TBSten/cream) arrived at after repeated improvement.
The scaffold includes a runtime / ksp / test module split, a four-layer processor, a golden-file test harness, and architecture rules placed in the project it creates.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/ksp-plugin-setup/PROMPT.md and follow its instructions
```

## What it does

The AI that receives the prompt does the following in order.

- Confirms project name, package / group ID, the first annotation name, setup scope and Kotlin/KSP versions with the user before starting
- Sparse-clones the repository and runs `scripts/scaffold.sh`. The agent never hand-copies or hand-substitutes. The script does the following, with the same result every time
  - copies `example/` and rearranges its directories to match the source sets
  - substitutes every placeholder and renames the `Greeting*` / `Example*` files
  - places the `META-INF/services` provider entry and installs five path-scoped `.claude/rules/*.md` files
- The scaffolded project contains:
  - the Gradle foundation (version catalog as single source of truth, `buildLogic` included build, `ksp.incremental=false`)
  - the runtime module (annotation declarations only, every KMP target)
  - the JVM-only ksp module (three top-level files and `feature/` `core/` `options/` `util/`. Dependencies go one way)
  - the `test` module with the KSP × KMP workaround
  - the kctfork + golden + Konsist test harness, and a GitHub Actions matrix CI
- The AI reviews the list of placed files and the layering
- Runs `scripts/verify.sh` (the four build checks. Logs go under `.local/tmp/`), records the goldens for the first time, and checks their content

## Referenced files

Instead of installing the skill locally, the AI sparse-clones the following from GitHub and uses them.

- [skills/dev-ksp-plugin/scripts/](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/scripts) — `scaffold.sh` (the single source of truth for the copy, substitute and rename spec) and `verify.sh` (build checks)
- [skills/dev-ksp-plugin/example/](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/example) — build files, processor skeleton, test infrastructure, CI workflows
- [skills/dev-ksp-plugin/references/](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/references) — build & CI details, processor design decisions, test infrastructure guide
- [skills/dev-ksp-plugin/assets/rules/](https://github.com/TBSten/skills/tree/main/skills/dev-ksp-plugin/assets/rules) — the `.claude/rules/*.md` templates

## Related

- Skill version: [skills/dev-ksp-plugin](../skills/dev-ksp-plugin.md) — install with `gh skill install tbsten/skills dev-ksp-plugin`
- [kotlin-maven-central-publish](./kotlin-maven-central-publish.md) — the full steps for publishing to Maven Central. This prompt leaves publishing to it
