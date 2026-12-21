---
name: kotlin-error-handling
description: >
  Kotlin (Multiplatform / Android / JVM) のエラーハンドリング・ワーニング検知をまとめて扱う。
  AppError (エラーコード付き sealed class)・toAppError・runSuspendCatching・HandleError / HandleWarning・
  retry などのユーティリティを script でプロジェクトに置き、規約を path 指定の rule として .claude/rules/ に入れる (setup)。
  指定した関数・クラス・画面で起こりうる異常系を洗い出し、Error / Warning / リトライ / 復帰に振り分けて改修しテストを足す (fix-abnormal-cases)。
  AppError の種類の追加 (add-error) と、CancellationException の握りつぶしや suspend 内の runCatching を script で探す規約レビュー (review) も行う。
  Use when requested: "エラーハンドリングを導入して", "kotlin-error-handling の setup", "AppError を入れて",
  "この関数の異常系を洗い出して", "異常系のハンドリングを足して", "エラー処理を考慮して直して", "warning を出すようにして",
  "AppError に種類を足して", "新しいエラーコードを追加", "エラーハンドリングをレビューして", "CancellationException を握りつぶしていないか見て".
metadata:
  status: Experimental
  group: Kotlin / Android アプリ開発
  dev-kotlin-android-app: always
---

# kotlin-error-handling

頼まれたことに合うモードを 1 つ選び、そのファイル **だけ** を読んで手順に従う。パスは `${CLAUDE_SKILL_DIR}` 基準。

| モード | こういう依頼 | 読むもの |
|---|---|---|
| **setup** | エラーハンドリングの基盤 (AppError など) と rule をプロジェクトに入れる | `references/setup.md` |
| **fix-abnormal-cases** | 指定した関数・クラス・画面の異常系を洗い出し、Error / Warning のハンドリングを足す | `references/fix-abnormal-cases.md` |
| **add-error** | `AppError` に種類 (エラーコード) を足す | `references/add-error.md` |
| **review** | エラーハンドリングが規約どおりかレビューする | `references/review.md` |

- 規約の本文は `references/conventions.md`。setup はこれを `.claude/rules/kotlin-error-handling.md` として入れる。他のモードは各ファイルの指示で読む
- `scripts/` の script は読解・書き換え・再実装せず、そのまま実行する
