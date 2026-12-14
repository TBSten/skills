---
tags: [skill-eval]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

このバッチ (Kotlin/JVM の単一モジュール) に cartesianProduct を入れたい。8 個の Sequence まで受けられて、transform を渡さなければ既存の Tuple で返ってくるようにして。
package は jp.fuga.batch.util で。

Input files: settings.gradle.kts, build.gradle.kts, src/main/kotlin/jp/fuga/batch/tuple/Tuple.kt
