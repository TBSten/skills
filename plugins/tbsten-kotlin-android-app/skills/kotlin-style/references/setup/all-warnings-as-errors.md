# `all-warnings-as-errors` を入れる

## Step 1: 置く場所を決める

| プロジェクトの形 | 置く場所 |
|---|---|
| build-logic / buildSrc に、Kotlin の設定をまとめた convention plugin がある | その plugin。全 module に効く |
| 無い | Kotlin を使う各 module の build ファイル |

## Step 2: 設定を足す

```kotlin
kotlin {
    compilerOptions {
        allWarningsAsErrors = true
    }
}
```

- `.kt` で書かれた plugin の中では、代入ではなく `allWarningsAsErrors.set(true)` と書く
- module に `kotlin { }` の拡張が無いときは、同じ設定を `tasks.withType<KotlinCompile>().configureEach { compilerOptions { allWarningsAsErrors.set(true) } }` に置く

## Step 3: 今ある警告を片付ける

設定を足した module のコンパイル task を実行する。警告があった箇所がエラーになる。

- 直せる警告は直す
- すぐに直せないものは、全体を緩めずに、その宣言に `@Suppress("<警告の名前>")` を理由のコメント付きで付ける
- 数が多くてこの場で直しきれないときは、壊れたビルドを残さない。設定を外し、警告の数と内訳を報告して、直してから有効にするかをユーザーに確認する

## Step 4: 確かめる

コンパイルが通ることと、`setup_report.py report` で `all-warnings-as-errors` が `ok` になることを確かめる。
