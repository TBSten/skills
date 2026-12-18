---
id: android-config-object
tags: [general]
category: project
detect: script
summary: minSdk・targetSdk など数年で変わりうる設定は AndroidConfig のような object の単体ファイルに切り出す
---

# android-config-object

- ある程度変わりうるアプリ設定は、`AndroidConfig` のような `object` に集め、その object だけの単体ファイルに置く。目安は「5 年以内に 1 度でも変わりうる」「定期的に更新が要る」もの
  - 例: `minSdk`・`targetSdk`・`compileSdk`・`buildToolsVersion`・JVM のバージョン (`jvmToolchain`・`JavaVersion`・`JvmTarget`)
- build ファイル (`build.gradle.kts`・convention plugin) には数値を直接書かず、object の定数を参照する。モジュールごとにバラバラに書くと、更新のたびに全部を探して直すことになり、直し漏れが出る
- script は上の設定に数値を直接書いた行を出す。object 側の `val` / `const val` 宣言の行は見ない
- `const val` の名前は PascalCase (`const-pascal-case`)

```kotlin
// NG: build.gradle.kts
android {
    compileSdk = 36
    defaultConfig {
        minSdk = 24
    }
}

// OK: build-logic/src/main/kotlin/AndroidConfig.kt
object AndroidConfig {
    const val CompileSdk = 36
    const val TargetSdk = 36
    const val MinSdk = 24
    const val JvmVersion = 17
}

// build.gradle.kts
android {
    compileSdk = AndroidConfig.CompileSdk
    defaultConfig {
        minSdk = AndroidConfig.MinSdk
    }
}
```
