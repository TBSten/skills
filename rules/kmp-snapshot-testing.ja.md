# kmp-snapshot-testing ルール

[English](./kmp-snapshot-testing.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin Multiplatform プロジェクトで、Kotest と Turbine を使ったスナップショット PBT (Property-Based Testing) を書くための Claude Code ルール。

## クイックスタート

### 1. ルールをインストール:

```bash
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-snapshot-testing
```

### 2. コーディング開始:

Claude Code がスナップショットテストのコードやテスト基盤を変更するときは、作業の前にテストのドキュメントを自動で読む。

## 動作内容

特定のパスのファイルを触るときにだけ働く **パストリガールール** である。次のパスのファイルを変更する前に、テストのドキュメントを読むよう Claude Code に指示する。

| パスパターン | 説明 |
|---|---|
| `**/jvmSnapshotTest/**/*.kt` | スナップショットテストファイル |
| `core/testing/**/*.kt` | コアテスト基盤 |
| `ui/core/testing/**/*.kt` | UI テスト基盤 |

### テスト骨格テンプレート

新しいテストは、AI にボイラープレートをゼロから書かせない。[`docs/test/templates/`](./kmp-snapshot-testing/docs/test/templates/) の骨格をコピーし、TODO を埋めて作る。

| テンプレート | 用途 |
|---|---|
| `templates/__Target__PbtSnapshotTest.kt` | StateHolder / ViewModel の PBT スナップショットテスト |
| `templates/__Target__LogicPbtSnapshotTest.kt` | ロジック・関数の PBT スナップショットテスト |
| `templates/__Target__ComposeSnapshotPbt.kt` | Compose UI の PBT スナップショットテスト |

## インストールされるファイル

| ファイル | 説明 |
|---|---|
| `.claude/rules/kmp-snapshot-testing.md` | ルール定義 (パストリガー) |
| [`docs/test/README.md`](./kmp-snapshot-testing/docs/test/README.md) | テスト戦略の概要 |
| [`docs/test/snapshot-test.md`](./kmp-snapshot-testing/docs/test/snapshot-test.md) | スナップショット PBT テストガイド (状態ホルダー、ロジック) |
| [`docs/test/compose-snapshot-test.md`](./kmp-snapshot-testing/docs/test/compose-snapshot-test.md) | Compose UI スナップショットテストガイド |
| `docs/test/templates/*.kt` | テスト骨格テンプレート (コピーして TODO を埋める) |

> **注意:** 再インストールすると、インストールしたファイルは上書きされる。[`docs/test/`](./kmp-snapshot-testing/docs/test/) 以下を自分で書き換えていた場合、その変更も消える。

## 関連

プロジェクトにスナップショットテストの基盤がまだ無いときは、`dev-kmp-snapshot-testing` スキルで用意できる。

```bash
gh skill install tbsten/skills dev-kmp-snapshot-testing
```
