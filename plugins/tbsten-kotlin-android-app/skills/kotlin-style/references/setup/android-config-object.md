# `android-config-object` を入れる

`setup_report.py report` の根拠に出た行 (build ファイルに直接書かれた SDK・JVM の版) を、1 つの object に集める。全部の行は `setup_report.py report <プロジェクト> --json` の `detail` か、`check_style.py <build ファイル>` の `android-config-object` の指摘で見られる。

## Step 1: object を置く場所を決める

| プロジェクトの形 | 置く場所 |
|---|---|
| build-logic / buildSrc がある | そこの `src/main/kotlin/AndroidConfig.kt`。object だけのファイルにする |
| 版を 1 箇所にまとめた仕組みが既にある (version catalog など) | 新しく object を作らず、Step 3 でその参照に書き換える |
| どちらも無い | `buildSrc/` を作る (下のとおり) |

```kotlin
// buildSrc/build.gradle.kts
plugins {
    `kotlin-dsl`
}

repositories {
    gradlePluginPortal()
}
```

## Step 2: object を書く

```kotlin
// buildSrc/src/main/kotlin/AndroidConfig.kt
object AndroidConfig {
    const val CompileSdk = 36
    const val TargetSdk = 36
    const val MinSdk = 24
    const val JvmVersion = 17
}
```

- 値は、今 build ファイルに書かれているものをそのまま移す。この作業で版を上げない
- 名前は PascalCase にする (`const-pascal-case`)。module によって値が違うものは、勝手にそろえず、違いが分かる名前で両方を持つ

## Step 3: build ファイルを参照に書き換える

```kotlin
android {
    compileSdk = AndroidConfig.CompileSdk
    defaultConfig {
        minSdk = AndroidConfig.MinSdk
    }
}

kotlin {
    jvmToolchain(AndroidConfig.JvmVersion)
}
```

`JavaVersion.VERSION_17` や `JvmTarget.JVM_17` のように数値で書けないものは、`JavaVersion.toVersion(AndroidConfig.JvmVersion)`・`JvmTarget.fromTarget(AndroidConfig.JvmVersion.toString())` で object から作る。

## Step 4: 確かめる

`./gradlew help` で build ファイルが読めることを確かめ、続けてコンパイル task を実行する。`setup_report.py report` で `android-config-object` が `ok` になることを確かめる。
