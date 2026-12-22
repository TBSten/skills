---
status: Experimental
group: Kotlin ライブラリ/ツール開発
---

# kotlin-compiler-plugin-setup Prompt

[日本語](./kotlin-compiler-plugin-setup.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A one-shot prompt that sets up a full multi-module Gradle project for a Kotlin Compiler Plugin.
No skill install is needed; just paste a URL.

## Run

Paste the following into Claude Code (or any coding agent):

```
Fetch https://raw.githubusercontent.com/TBSten/skills/refs/heads/main/prompts/kotlin-compiler-plugin-setup/PROMPT.md and follow its instructions
```

## What happens

1. Confirms the project name, group ID, plugin ID, setup scope, and Kotlin/Java versions
2. Sparse-clones the repo and runs [`scaffold.sh`](https://github.com/TBSten/skills/blob/main/skills/kotlin-compiler-plugin/scripts/scaffold.sh) to generate the project with every name, package and ID replaced
3. The agent reviews the result (plugin ID, package, versions, missed replacements) and verifies the build with `jvmTest` and the integration tests. If needed, it also explains how to support several Kotlin versions

What gets generated:

- settings + version catalog, buildSrc convention plugins
- compiler-plugin (FIR + IR)
- Gradle plugin wrapper (KotlinCompilerPluginSupportPlugin)
- Kotlin Multiplatform runtime
- a kctfork + Kotest unit test, and JVM/KMP integration tests

## Related

- Skill version: [kotlin-compiler-plugin](../skills/kotlin-compiler-plugin.md). Install it when you also want help with development, review and Kotlin version support after setup (`gh skill install tbsten/skills kotlin-compiler-plugin`)
- The skeleton the project is generated from and the design notes live in the skill's [`example/`](https://github.com/TBSten/skills/tree/main/skills/kotlin-compiler-plugin/example) and [`references/setup/`](https://github.com/TBSten/skills/tree/main/skills/kotlin-compiler-plugin/references/setup)
