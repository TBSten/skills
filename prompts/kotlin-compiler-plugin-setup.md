---
status: Experimental
group: Kotlin ライブラリ/ツール開発
---

# kotlin-compiler-plugin-setup Prompt

[日本語](./kotlin-compiler-plugin-setup.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

One-shot prompt version of the [kotlin-compiler-plugin skill](../skills/kotlin-compiler-plugin.md) (setup mode). Without installing any skill, it sets up a full multi-module Gradle project for a Kotlin Compiler Plugin. The project it sets up contains buildSrc convention plugins, compiler-plugin (FIR + IR), Gradle plugin wrapper, Kotlin Multiplatform runtime, unit tests (kctfork + Kotest), and integration tests.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-compiler-plugin-setup/PROMPT.md and follow its instructions
```

## What it does

- Confirms project name, group ID, plugin ID, setup scope, and Kotlin/Java versions before starting
- Sparse-clones the repo and runs `scripts/scaffold.sh` as-is (no copying file contents by hand). The script generates the following from the `example/` skeleton with every name/package/ID replaced
  - settings + version catalog, buildSrc convention plugins
  - compiler-plugin, and AutoService + KSP registration classes (CommandLineProcessor / CompilerPluginRegistrar, `supportsK2 = true`, no-op IR transformer, FIR registrar)
  - KMP runtime, gradle-plugin wrapper (KotlinCompilerPluginSupportPlugin)
  - a kctfork + Kotest unit test, and JVM/KMP integration tests using `kotlinCompilerPluginClasspath`
- The agent reviews the generated files (whether the plugin ID, package and versions are correct, and whether any replacement was missed)
- Verifies the build (`jvmTest` + integration test runs) and optionally guides multi-Kotlin-version support strategies

## Referenced files

Instead of installing the skill locally, the agent fetches these from GitHub:

- [skills/kotlin-compiler-plugin/scripts/scaffold.sh](https://github.com/TBSten/skills/blob/main/skills/kotlin-compiler-plugin/scripts/scaffold.sh) — scaffold script executed locally after a sparse clone
- [skills/kotlin-compiler-plugin/example/](https://github.com/TBSten/skills/tree/main/skills/kotlin-compiler-plugin/example) — complete project skeleton (Gradle build files + Kotlin sources with `Example` prefix)
- [skills/kotlin-compiler-plugin/references/setup/](https://github.com/TBSten/skills/tree/main/skills/kotlin-compiler-plugin/references/setup) — design notes for plugin registration, Gradle plugin implementation, testing patterns, publish convention, multi-version setup

## Related

- Skill version: [skills/kotlin-compiler-plugin](../skills/kotlin-compiler-plugin.md) — install with `gh skill install tbsten/skills kotlin-compiler-plugin`
