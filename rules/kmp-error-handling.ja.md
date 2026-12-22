# kmp-error-handling ルール

[English](./kmp-error-handling.md)

> **Archived:** このルールは [kotlin-error-handling スキル](../skills/kotlin-error-handling.ja.md) に移行した。スキルの setup を実行すると、同じ規約が rule としてプロジェクトに入る。

Kotlin Multiplatform + Compose プロジェクトで、エラーハンドリングと警告の検知の規約を守らせる [Claude Code](https://docs.anthropic.com/en/docs/claude-code) ルール。

## クイックスタート

### 1. ルールをインストール:

```bash
curl -fsSL \
  https://raw.githubusercontent.com/tbsten/skills/main/rules/install.sh | \
  bash -s -- kmp-error-handling
```

### 2. コーディング開始:

エラーハンドリング関連のファイルを変更すると、Claude Code が自動的にエラーハンドリング規約を適用する。対象は `domain/**/error/`, `domain/**/util/`, `data/`, `core/**/*Catching*`, `app/**/ErrorHandling*`, `ui/**/error/`。

## 機能

特定のパスのファイルを変更するときに読み込まれる **パストリガー型のルール** で、4 層 KMP アーキテクチャ全体のエラーハンドリングのパターンをそろえる。

### 主要な規約

1. **AppError sealed class** — エラーコード体系（1xxx=ネットワーク, 2xxx=認証, 3xxx=データ, 9xxx=その他）と `shouldAutoRetry` フラグによるエラー分類
2. **エラーマッピング** — Data 層で HTTP/IO/シリアライズ例外を `toAppError()` で `AppError` に統一変換
3. **CancellationException の扱い** — 必ず再スロー。suspend 関数内では `runCatching` の代わりに `runSuspendCatching` を使用
4. **HandleError / HandleWarning** — エラー・警告のハンドラ。Domain 層で interface を定義し、UI/Data 層で実装し、App 層で DI を使って組み合わせる
5. **リトライ・リカバリユーティリティ** — retry, backoff, recover, timeout, measure を `suspend () -> R` の拡張関数として提供する。関数をつなげて (チェーンで) 使える

### 層ごとの責務

| 層 | 責務 |
|---|---|
| **Domain** | `AppError`, `HandleError`, `HandleWarning` interface 定義、retry/recover ユーティリティ提供 |
| **Data** | 生の例外を `AppError` にマッピング、`CrashlyticsHandleError` などの実装 |
| **UI** | `HandleErrorDefault`（Observable なエラーリスト）の実装、ViewModel での `handleError { }` パターン |
| **App** | DI バインディング設定、`plus` 演算子で複数ハンドラを合成 |

### コピーして使える完全実装

[`docs/error-handling/examples/`](./kmp-error-handling/docs/error-handling/examples/) に規約に沿った完全実装を同梱している。AI に毎回実装させず、必要なファイルをコピーし、package 名を書き換えて使う。配置先は各ファイル先頭の TODO コメントに書いてある。

| ファイル | 内容 | 配置先の層 |
|---|---|---|
| `AppError.kt` | エラーモデル（sealed class、全サブクラス） | Domain |
| `ToAppError.kt` | 例外 → AppError マッピング | Data |
| `RunSuspendCatching.kt` | suspend 関数用 runCatching 代替 | Domain / Core |
| `SuspendFunctionChain.kt` | retry など 9 ユーティリティの完全実装 | Domain |
| `HandleError.kt` / `HandleWarning.kt` | ハンドラ interface | Domain |
| `HandleErrorDefault.kt` | UI 向けデフォルト実装（Observable なエラーリスト） | UI |
| `ErrorHandlingProviders.kt` | DI バインディング（Metro の書き方。使っている DI ライブラリに合わせて書き換える） | App |
| `HandleErrorForTest.kt` | テスト用 Fake（HandleErrorForTest / HandleWarningForTest） | テストコード |

## インストールされるファイル

| ファイル | 説明 |
|---|---|
| `.claude/rules/kmp-error-handling.md` | ルール定義（パストリガー型） |
| `docs/error-handling/examples/*.kt` | すべての規約について、コピーして使える完全実装 |

## カスタマイズ

インストール後、エラーコード体系やリトライ戦略をプロジェクトの要件に合わせて調整する。

> **注意:** 再インストールすると、インストールしたファイルは上書きされる。[`docs/error-handling/`](./kmp-error-handling/docs/error-handling/) 以下をローカルで書き換えていても、その変更は失われる。
