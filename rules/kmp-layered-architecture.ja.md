# kmp-layered-architecture ルール

[English](./kmp-layered-architecture.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin Multiplatform + Compose プロジェクト向けの 4 層アーキテクチャ (App / UI / Domain / Data) を守らせる [Claude Code](https://docs.anthropic.com/en/docs/claude-code) ルール。

## クイックスタート

### 1. ルールをインストール:

```bash
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-layered-architecture
```

### 2. コーディング開始:

`app/`, `ui/`, `domain/`, `data/` ディレクトリ内のファイルを変更すると、Claude Code が自動的にアーキテクチャドキュメントを読んでから作業する。

## 動作内容

特定のパスのファイルを変更するときに読み込まれる **パストリガー型のルール** である。4 層のいずれかのコードを変更するとき、対応するアーキテクチャドキュメントを先に読むよう Claude Code に指示する。

| パスパターン | ドキュメント |
|---|---|
| `app/**/*.kt` | [`docs/architecture/app.md`](./kmp-layered-architecture/docs/architecture/app.md) |
| `ui/**/*.kt` | [`docs/architecture/ui.md`](./kmp-layered-architecture/docs/architecture/ui.md) |
| `domain/**/*.kt` | [`docs/architecture/domain.md`](./kmp-layered-architecture/docs/architecture/domain.md) |
| `data/**/*.kt` | [`docs/architecture/data.md`](./kmp-layered-architecture/docs/architecture/data.md) |

### 規約の機械検証と feature の雛形生成

規約が守られているかを AI の記憶に頼らずに確かめられるよう、次のものを同梱している。

- **[`docs/architecture/templates/ArchitectureConventionTest.kt`](./kmp-layered-architecture/docs/architecture/templates/ArchitectureConventionTest.kt)** — [Konsist](https://docs.konsist.lemonappdev.com/) で書いた規約テストのテンプレート。層の間の依存が `README.md` の依存図どおりか、`Providers` サフィックスを使っているか (`Module` や単数形の `Provider` は禁止)、`Impl` / `Fake` の命名規則どおりかを検証する。jvmTest に置き、冒頭の TODO 定数を書き換えて使う。
- **[`tools/kmp-layered-architecture/new-feature.sh`](./kmp-layered-architecture/tools/kmp-layered-architecture/new-feature.sh)** — 新しい feature の雛形を作る script。[`docs/architecture/templates/feature/`](./kmp-layered-architecture/docs/architecture/templates/feature/) から `ui/feature/<name>/` (Screen / ViewModel / Navigation) を生成する。既存ファイル (settings.gradle.kts, ui/navigation の各ファイル, DI Providers) への追記は自動化できない。そのため script は追記すべきスニペットを stdout に出し、それを AI または人間が適用する。

```bash
bash tools/kmp-layered-architecture/new-feature.sh Home com.example.app.ui.feature.home
```

## インストールされるファイル

| ファイル | 説明 |
|---|---|
| `.claude/rules/kmp-layered-architecture.md` | ルール定義 (パストリガー) |
| [`docs/architecture/README.md`](./kmp-layered-architecture/docs/architecture/README.md) | アーキテクチャ概要と層の依存関係図 |
| [`docs/architecture/app.md`](./kmp-layered-architecture/docs/architecture/app.md) | App 層: エントリーポイント、DI、フレーバー処理 |
| [`docs/architecture/ui.md`](./kmp-layered-architecture/docs/architecture/ui.md) | UI 層: 画面、ViewModel、ナビゲーション |
| [`docs/architecture/domain.md`](./kmp-layered-architecture/docs/architecture/domain.md) | Domain 層: UseCase、Repository (インターフェース) |
| [`docs/architecture/data.md`](./kmp-layered-architecture/docs/architecture/data.md) | Data 層: Repository 実装、API クライアント |
| [`docs/architecture/templates/ArchitectureConventionTest.kt`](./kmp-layered-architecture/docs/architecture/templates/ArchitectureConventionTest.kt) | Konsist 規約テストテンプレート |
| `docs/architecture/templates/feature/*` | feature scaffold テンプレート (Screen / ViewModel / Navigation) |
| [`tools/kmp-layered-architecture/new-feature.sh`](./kmp-layered-architecture/tools/kmp-layered-architecture/new-feature.sh) | feature scaffold script (`bash` で実行) |

## カスタマイズ

インストール後、[`docs/architecture/`](./kmp-layered-architecture/docs/architecture/) 内のドキュメントをプロジェクト固有のアーキテクチャ方針、命名規則、DI フレームワークに合わせて編集する。

> **注意:** 再インストールすると、インストールしたファイルは上書きされる。[`docs/architecture/`](./kmp-layered-architecture/docs/architecture/) や [`tools/kmp-layered-architecture/`](./kmp-layered-architecture/tools/kmp-layered-architecture/) 以下をローカルで書き換えていても、その変更は失われる。
