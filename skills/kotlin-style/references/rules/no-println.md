---
id: no-println
tags: [general]
category: project
detect: script
summary: println を残さず、アプリ用の logger interface でログする
---

# no-println

- `println` / `print` / `System.out` / `System.err` / `printStackTrace()` を残さない
- ログを出したいときは、アプリ用の logger interface を用意してそれを使う。あとで実装 (出力先・ライブラリ) を差し替えられるようにする
- `fun main` のあるファイルは候補 (check) として出す。CLI の本来の出力なら対象外だが、それも出力用の interface を通すと差し替えやテストがしやすい

```kotlin
// NG
println("loaded: $count")
// OK
fun interface AppLogger {
    fun log(message: String)
}

logger.log(message = "loaded: $count")
```
