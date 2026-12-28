# setup: `:domain:model` と Samples / ArbFactory の基盤を入れる

`:domain:model` と `:domain:model:testing` を用意し、`Samples` / `ArbFactory` の基盤 (KSP を使うなら processor も) を `scripts/setup.py` で置き、規約を `.claude/rules/kotlin-domain-model.md` として入れる。
AI の仕事は、モジュール構成を決めること、Gradle の設定を書くこと、ビルドを通すこと。

## Step 1: プロジェクトを調べる

次を調べる。分からないものだけユーザーに聞く。

| 調べること | 見る場所 | 使い道 |
|---|---|---|
| モジュール構成 | `settings.gradle(.kts)` の `include` | 既に `:domain` / `:domain:model` / `:core:model` などがあるか (Step 2) |
| model の今の置き場所 | `data class` / `value class` / `sealed` の宣言 | 散らばっていれば、setup の後に organize モードを勧める |
| Kotlin の種類 | `kotlin("jvm")` / `kotlin("multiplatform")` / Android | source set (`src/main/kotlin` か `src/commonMain/kotlin`) |
| build の書き方 | version catalog (`gradle/libs.versions.toml`)・convention plugin (`build-logic` など) | Step 3 の書き方 |
| kotest の有無 | `io.kotest` の依存 | Step 3 で `kotest-property` を足す |
| KSP の有無 | `com.google.devtools.ksp` plugin | Step 2 の KSP の選択 |
| package の付け方 | 既存の `.kt` の `package` 行 | Step 2 の package |

既に `Samples` / `ArbFactory` に当たるものがあるときは setup を始める前にユーザーに伝え、既存を使い続けるか置き換えるかを決めてもらう (script も終了 3 で止まる)。

## Step 2: 構成を決める

- **モジュール**: 既定は `:domain:model` と `:domain:model:testing`。既に `:domain` 1 つにまとめる規約なら `:domain` と `:domain:testing`、`:core:model` のような同じ役割のモジュールがあればそれを使う。新しく作るか既存を使うかは、既存の構成を見せてユーザーに確かめる
- **package**: testing の package は model の package に `.testing` を付けたもの (例: `com.example.domain.model.testing`)
- **KSP で Arb を生成するか**: ユーザーに聞く。判断材料として次を伝える
  - 使う: model のプロパティを足しても `arbFactory()` を直さなくてよい。enum / sealed の重みを引数で変えられる。KSP の plugin と processor モジュールが 1 つ増える
  - 使わない: `arbFactory()` を `arbitrary { }` で手で書く。プロパティを足したときの直し漏れは review モードの `check.py` が warning で拾う
  - 検証済みは Kotlin/JVM のモジュール。KMP の `commonMain` で KSP を使う構成は確かめていないので、KMP で使うならその旨を伝えてから試す
- KSP を使うなら processor モジュールの置き場所も決める (既定 `:domain:model:testing:processor`、package は testing の package に `.processor`)

## Step 3: Gradle を書く

プロジェクトの書き方 (version catalog・convention plugin・`projects.` の typesafe accessor) に合わせる。版は Maven Central で最新の安定版を調べて使う。

- `settings.gradle(.kts)` に `include(":domain:model")` `include(":domain:model:testing")` (KSP なら processor も) を足す
- `:domain:model`: Kotlin の plugin だけ。プロジェクトモジュールにも framework にも依存させない
- `:domain:model:testing`: `api(project(":domain:model"))` と `api("io.kotest:kotest-property:<版>")`
- KSP を使うなら `:domain:model:testing` に次を足す。processor モジュールの `build.gradle.kts` は script が置く (既にあれば触らない) ので、version catalog などに合わせて書き換える

```kotlin
plugins {
    id("com.google.devtools.ksp")
}

dependencies {
    ksp(project(":domain:model:testing:processor"))
}

ksp {
    arg("kotlinDomainModel.generateArb", "<testing の package>.GenerateArb") // setup.py の結果の ksp_arg
}
```

- 使う側: feature・data などは `implementation(project(":domain:model"))`、テストは `testImplementation(project(":domain:model:testing"))`。Preview で Samples を使う UI のモジュールは `implementation` (Android の Preview 専用なら `debugImplementation`)

## Step 4: script を実行する

まず `--dry-run` で置き場所を確かめ、良ければ `--dry-run` を外して実行する。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/setup.py --project <ルート> \
  --model <:domain:model の source set> \
  --testing <:domain:model:testing の source set>:<package> \
  [--ksp <processor モジュールのディレクトリ>:<package>] [--rule-path <glob>] --dry-run
```

- 例: `--model domain/model/src/main/kotlin --testing domain/model/testing/src/main/kotlin:com.example.domain.model.testing --ksp domain/model/testing/processor:com.example.domain.model.testing.processor`
- rule の `paths:` は `:domain:model` と testing の source set になる。model を使う側 (feature など) でも効かせたいなら `--rule-path` で足す
- 最終行の JSON の `status` が `OK` なら成功。`ksp_arg` を Step 3 の `ksp { arg(...) }` に使う
- 終了 2 (置き場所に内容の違うファイルがある) は、上書きしてよいかユーザーに聞き、良ければ `--force`
- 終了 3 (基盤の型が他の場所にある) は Step 1 の最後の段落に戻る

## Step 5: 既にある model に Samples を足し、ビルドする

`:domain:model` に model が既にあるなら、add-model モードの Step 3〜5 (`scaffold_samples.py` で Samples のひな形を作り、代表値を埋める) を全ての model に行う。
model が feature などに散らばっているなら、先に organize モードで移す。

プロジェクトのビルドとテスト (例: `./gradlew :domain:model:testing:build`) を通し、`review` モードの `check.py` で error が 0 件であることを確かめる。
報告には、作った・使ったモジュール、KSP を使うか、置いたファイルの一覧、rule の場所、ユーザーに決めてもらったことを書く。
