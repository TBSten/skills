# setup: 基盤のコードと rule を入れる

`AppError` などの基盤を `scripts/setup.py` でプロジェクトに置き、規約を `.claude/rules/kotlin-error-handling.md` として入れる。
AI の仕事は、置き場所を決めること、script が残した TODO を合わせること、ビルドを通すこと。

## Step 1: プロジェクトを調べる

次を調べる。分からないものだけユーザーに聞く。

| 調べること | 見る場所 | 使い道 |
|---|---|---|
| モジュール構成と source set | `settings.gradle(.kts)` の `include`、各モジュールの `src/*/kotlin` | Step 2 の置き場所 |
| package の付け方 | 既存の `.kt` の `package` 行 | Step 2 の package |
| HTTP クライアント | 依存 (Ktor / Retrofit・OkHttp / なし) | Step 4 の `ToAppError.kt` |
| DI | 依存 (どの DI framework か / なし) と、既存の provide の書き方 | Step 4 の provide |
| Compose の有無 | `androidx.compose.runtime` / Compose Multiplatform の依存 | `HandleErrorDefault.kt` を置くか |
| テスト用の置き場所 | 共通のテスト用モジュール (`core/testing` など) か `src/commonTest` | `HandleErrorForTest.kt` |

既に `AppError` / `HandleError` に当たるものがあるときは setup を始める前にユーザーに伝え、既存を使い続けるか置き換えるかを決めてもらう (script も終了 3 で止まる)。

## Step 2: 置き場所を決める

ファイルは 5 つの層に属する。層ごとに「source set のディレクトリ」と「package」を決める。

| 層 | 置くファイル | 例 |
|---|---|---|
| `common` | `RunSuspendCatching` `SuspendFunctionChain` (どの層からも使うコルーチンのユーティリティ) | `core/common/src/commonMain/kotlin` : `com.example.common.coroutines` |
| `domain` | `AppError` `HandleError` `HandleWarning` | `domain/src/commonMain/kotlin` : `com.example.domain.error` |
| `data` | `ToAppError` | `data/src/commonMain/kotlin` : `com.example.data.error` |
| `ui` | `HandleErrorDefault` | `ui/core/src/commonMain/kotlin` : `com.example.ui.error` |
| `test` | `HandleErrorForTest` (`HandleWarningForTest` も入っている) | `core/testing/src/commonMain/kotlin` : `com.example.testing.error` |

- source set のディレクトリは、KMP なら `src/commonMain/kotlin`、Kotlin/JVM・Android なら `src/main/kotlin` (Android で `src/main/java` に Kotlin を置いているならそこ)
- 「テスト用 Fake は testing モジュールに」のような指定は `test` 層の置き場所にする。テスト専用モジュールでもテストから使う側は main の source set なので、`testing/src/main/kotlin` (KMP なら `commonMain`) を渡す。共通のテスト用モジュールが無ければ、テストする側のモジュールの `src/test/kotlin` (KMP なら `commonTest`) に置く
- `common` は、どの層からも依存できる共通モジュール (`core/common`・`shared/util` など) があればそこにする。無ければ渡さない (`domain` に置かれる)
- 層を分けていないプロジェクトは `domain` だけ渡せばよい (渡さなかった層は `domain` と同じ場所に置かれる)
- 置かないファイルは `--skip <ファイル名 (拡張子なし)>` で外す。Compose が無いなら `HandleErrorDefault`、HTTP 通信が無いなら `ToAppError` を外す
- 層の間で package が違えば、script が必要な import を足す

## Step 3: script を実行する

まず `--dry-run` で置き場所を確かめ、良ければ `--dry-run` を外して実行する。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/setup.py --project <ルート> \
  --layer common=<dir>:<package> --layer domain=<dir>:<package> --layer data=<dir>:<package> --layer ui=<dir>:<package> \
  --layer test=<dir>:<package> [--skip <ファイル>] [--rule-path <glob>] --dry-run
```

- rule の `paths:` は、置いたディレクトリと `**/*ViewModel.kt` `**/*Repository*.kt` `**/*DataSource*.kt` `**/*UseCase.kt` になる。プロジェクトの命名が違えば `--rule-path` で渡し直す (渡すと既定の 4 つは使われない。置いたディレクトリは常に入る)
- 最終行の JSON の `status` が `OK` なら成功。`todos` に残った TODO の位置が出る
- 終了 2 (置き場所に内容の違うファイルがある) は、上書きしてよいかユーザーに聞き、良ければ `--force`。手で直したファイルを残すなら `--skip`
- 終了 3 (基盤の型が他の場所にある) は Step 1 の最後の段落に戻る

## Step 4: 残った TODO を合わせ、DI に登録する

`todos` に出た箇所を直す。直し終えた TODO コメントは消す。

- `ToAppError.kt`: 例は Ktor 3 + kotlinx.serialization。Ktor 3 を使っているなら直すところは無く、TODO コメントを消すだけでよい。Retrofit / OkHttp なら `HttpException` (`code()`)・`SocketTimeoutException`・`IOException`・`JsonDataException` などに読み替える。ステータスコードと `AppError` の対応は変えない
- `HandleErrorDefault.kt` の「ログ出力等」: プロジェクトにロガーがあればそれで出力し、無ければ TODO を消す
- DI への登録: 使っている DI framework の慣習 (モジュール・ファイルの置き場所・命名) に従い、既存の provide と同じ書き方で `HandleError` と `HandleWarning` を provide する。この skill は DI ごとの書き方を持たない
  - `HandleError` は `HandleErrorDefault` をアプリで 1 つ (singleton) にして、それを `HandleError` としても渡す (UI が同じインスタンスのエラー一覧を観測するため)。Crashlytics などの実装を足すときは `plus` で合成したものを `HandleError` として provide する
  - DI が無いなら、アプリの起動処理で実装を作って渡す箇所を報告に書く
- `HandleWarning` の通知先 (Debug は println、Release は Crashlytics など) はユーザーに聞く
- 依存が足りなければ足す: `common` (渡さなければ `domain`) に `kotlinx-coroutines-core`、`common` を分けたなら `domain` とそれを使うモジュールから `common` への依存、`ui` に Compose runtime、`data` に HTTP クライアントと serialization

## Step 5: ビルドして報告する

プロジェクトのコンパイルタスク (例: `./gradlew compileKotlinJvm` / `./gradlew assembleDebug`) を実行し、通ることを確かめる。
報告には、置いたファイルの一覧・rule の場所・Step 4 で直したこと・ユーザーに決めてもらったことを書く。
最後に、既存コードの異常系を見直すなら fix-abnormal-cases モード、規約違反を探すなら review モードが使えると 1 文で伝える。
