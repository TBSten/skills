---
tags: [skill-eval]
max_turns: 30
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

order-summary (Kotlin/JVM の単一モジュール) に Tuple のユーティリティを入れてください。Pair / Triple だと 4 つ以上をまとめられなくて困っています。

- パッケージは `com.example.orders.tuple`
- 最大サイズはデフォルトのままで、部品は全部入りで OK
- 確認なしで進めて、ビルドが通るところまで確かめてください

Input files: settings.gradle.kts, build.gradle.kts, src/main/kotlin/com/example/orders/OrderSummary.kt
