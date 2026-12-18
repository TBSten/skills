---
id: extension-file-name
tags: [general]
category: naming
detect: script
summary: 拡張関数のファイル名は XxxExt.kt にそろえ、Extension は使わない
---

# extension-file-name

- 拡張関数・拡張プロパティだけを置くファイルは `XxxExt.kt` と名付ける (`StringExt.kt`・`FlowExt.kt`)。`XxxExtension.kt`・`XxxExtensions.kt` は使わない
- script は、拡張だけを宣言しているファイルのうち、`Extension(s).kt` で終わるものを違反、`Util(s).kt` / `Helper(s).kt` で終わるものを候補として出す
- Gradle の extension クラス (`project.extensions` に登録するクラス) のように、拡張関数ではないものを置くファイルは対象外
