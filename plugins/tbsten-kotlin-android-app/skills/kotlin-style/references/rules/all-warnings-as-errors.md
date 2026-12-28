---
id: all-warnings-as-errors
tags: [general]
category: project
detect: script
summary: ビルド設定で kotlin.compilerOptions.allWarningsAsErrors = true を強く推奨する
---

# all-warnings-as-errors

- ビルド設定で `kotlin { compilerOptions { allWarningsAsErrors = true } }` を有効にする。警告は放っておくと溜まり、新しい警告に気付けなくなる
- convention plugin (build-logic / buildSrc) で全モジュールにまとめて設定するのがよい
- script は、対象のファイルを含む Gradle プロジェクト (git のルートまで) の build ファイルと build-logic / buildSrc のどこにも `allWarningsAsErrors = true` が無いとき、プロジェクトごとに 1 件だけ出す
- 一時的に外したい警告は、全体を緩めずに `@Suppress` を理由のコメント付きで個別に付ける

```kotlin
kotlin {
    compilerOptions {
        allWarningsAsErrors = true
    }
}
```
