---
id: extract-private-functions
tags: [general]
category: functions
detect: candidate
summary: 長い処理は private fun に切り出す
---

# extract-private-functions

- 長い処理は、手順ごとに「何をするか」を名前にした `private fun` に切り出す。呼び出し側は手順の並びだけが読めるようにする
- `Application.onCreate` は `setupXxx()` (例: `setupLogging()`・`setupDi()`・`setupCrashReporting()`) の呼び出しだけに分ける
- script は本体が 30 行を超える関数を候補にする。候補を確定するときは、手順に分けられるかで判断する (長い `when` の分岐表など、分けると読みにくくなるものは指摘しない)

```kotlin
// OK
class App : Application() {
    override fun onCreate() {
        super.onCreate()
        setupLogging()
        setupDi()
        setupCrashReporting()
    }
}
```
