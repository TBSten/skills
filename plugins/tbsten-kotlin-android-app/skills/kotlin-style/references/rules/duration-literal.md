---
id: duration-literal
tags: [general]
category: types
detect: script
summary: 時間は Duration リテラル (2.seconds) で書く
---

# duration-literal

- 時間は `kotlin.time.Duration` のリテラルで書く (`2.seconds`・`500.milliseconds`)。数値のミリ秒・`TimeUnit`・`java.time.Duration.ofXxx` を使わない

```kotlin
// NG
delay(2000)
val timeoutMillis: Long = 5_000
// OK
delay(2.seconds)
val timeout = 5.seconds
```
