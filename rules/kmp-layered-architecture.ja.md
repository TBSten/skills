# kmp-layered-architecture ルール

[English](./kmp-layered-architecture.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin Multiplatform + Compose プロジェクトで、4 層アーキテクチャ (App / UI / Domain / Data) を Claude Code に守らせる [Claude Code](https://docs.anthropic.com/en/docs/claude-code) ルール。

## インストール

```bash
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-layered-architecture
```

インストール後、[`docs/architecture/`](./kmp-layered-architecture/docs/architecture/) のドキュメントを、プロジェクトの方針・命名規則・DI フレームワークに合わせて書き換える。

## 使い方

特別な頼み方は要らない。`app/` `ui/` `domain/` `data/` の `.kt` を変更するとき、Claude Code はその層のドキュメントを先に読んでから作業する (パストリガー型のルール)。

| パスパターン | 読むドキュメント |
|---|---|
| `app/**/*.kt` | [`docs/architecture/app.md`](./kmp-layered-architecture/docs/architecture/app.md) — エントリーポイント、DI、フレーバー処理 |
| `ui/**/*.kt` | [`docs/architecture/ui.md`](./kmp-layered-architecture/docs/architecture/ui.md) — 画面、ViewModel、ナビゲーション |
| `domain/**/*.kt` | [`docs/architecture/domain.md`](./kmp-layered-architecture/docs/architecture/domain.md) — UseCase、Repository (インターフェース) |
| `data/**/*.kt` | [`docs/architecture/data.md`](./kmp-layered-architecture/docs/architecture/data.md) — Repository 実装、API クライアント |

層どうしの依存関係図は [`docs/architecture/README.md`](./kmp-layered-architecture/docs/architecture/README.md) にある。

新しい feature を作るときは、同梱の script で `ui/feature/<name>/` (Screen / ViewModel / Navigation) の雛形を生成できる。

```bash
bash tools/kmp-layered-architecture/new-feature.sh Home com.example.app.ui.feature.home
```

## 規約の機械検証

[`docs/architecture/templates/ArchitectureConventionTest.kt`](./kmp-layered-architecture/docs/architecture/templates/ArchitectureConventionTest.kt) は、[Konsist](https://docs.konsist.lemonappdev.com/) で書いた規約テストのテンプレートである。
jvmTest に置き、冒頭の TODO 定数を書き換えて使う。次のことを検証する。

- 層の間の依存が依存図どおりか
- `Providers` サフィックスを使っているか (`Module` や単数形の `Provider` は禁止)
- `Impl` / `Fake` の命名規則どおりか

## 制約

- 雛形 script は、既存ファイル (`settings.gradle.kts`、ui/navigation の各ファイル、DI Providers) へは追記しない。追記すべきスニペットを stdout に出すので、AI または人間が適用する
- 再インストールすると、インストールしたファイルは上書きされる。[`docs/architecture/`](./kmp-layered-architecture/docs/architecture/) や [`tools/kmp-layered-architecture/`](./kmp-layered-architecture/tools/kmp-layered-architecture/) 以下のローカルの変更は失われる
