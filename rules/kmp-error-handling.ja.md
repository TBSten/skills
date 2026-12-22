# kmp-error-handling ルール

[English](./kmp-error-handling.md)

> **Archived:** このルールは [kotlin-error-handling スキル](../skills/kotlin-error-handling.ja.md) に移行した。スキルの setup を実行すると、同じ規約が rule としてプロジェクトに入る。

Kotlin Multiplatform + Compose プロジェクトで、エラーハンドリングと警告の検知の規約を守らせる [Claude Code](https://docs.anthropic.com/en/docs/claude-code) ルール。

## インストール

```bash
curl -fsSL \
  https://raw.githubusercontent.com/tbsten/skills/main/rules/install.sh | \
  bash -s -- kmp-error-handling
```

## 使い方

特別な頼み方は要らない。次のパスのファイルを変更するとき、Claude Code がエラーハンドリングの規約を適用する (パストリガー型のルール)。

`domain/**/error/`, `domain/**/util/`, `data/`, `core/**/*Catching*`, `app/**/ErrorHandling*`, `ui/**/error/`

## 主な規約

1. **AppError sealed class** — エラーコード体系 (1xxx=ネットワーク, 2xxx=認証, 3xxx=データ, 9xxx=その他) と `shouldAutoRetry` フラグでエラーを分類する
2. **エラーマッピング** — Data 層で HTTP / IO / シリアライズの例外を `toAppError()` で `AppError` に変換する
3. **CancellationException の扱い** — 必ず再スローする。suspend 関数の中では `runCatching` の代わりに `runSuspendCatching` を使う
4. **HandleError / HandleWarning** — Domain 層で interface を定義し、UI / Data 層で実装し、App 層で DI を使って組み合わせる
5. **リトライ・リカバリ** — retry, backoff, recover, timeout, measure を `suspend () -> R` の拡張関数としてつなげて使う

規約に沿った完全な実装を [`docs/error-handling/examples/`](./kmp-error-handling/docs/error-handling/examples/) に同梱している。
AI に毎回実装させず、必要なファイルをコピーし、package 名を書き換えて使う。配置先の層は各ファイル先頭の TODO コメントに書いてある。

## カスタマイズと注意

- インストール後、エラーコード体系やリトライ戦略をプロジェクトの要件に合わせて調整する
- DI バインディングの例 (`ErrorHandlingProviders.kt`) は Metro の書き方である。使っている DI ライブラリに合わせて書き換える
- 再インストールすると、インストールしたファイルは上書きされる。[`docs/error-handling/`](./kmp-error-handling/docs/error-handling/) 以下のローカルの変更は失われる
