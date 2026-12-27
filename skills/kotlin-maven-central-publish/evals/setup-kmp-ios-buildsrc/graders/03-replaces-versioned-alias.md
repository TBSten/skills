---
type: llm
focus: trace
weight: 1
---

Following the script's action_required output, the alias(libs.plugins.kotlin.multiplatform) request in kvstore-core/build.gradle.kts is replaced with id(libs.plugins.kotlin.multiplatform.get().pluginId), and the root build.gradle.kts alias line is likewise replaced (removing it also works).
