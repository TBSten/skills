---
tags: [skill-eval]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

shared モジュールで、tuple とかと同じ要領で `cartesianProduct(sequenceA, sequenceB)` みたいな全組み合わせを作る関数を使えるようにして。
4 つまで受けられれば十分。確認は要らないのでそのまま進めて。ビルドはしなくていいです。

Input files: settings.gradle.kts, shared/build.gradle.kts, shared/src/commonMain/kotlin/com/acme/app/util/StringExt.kt
