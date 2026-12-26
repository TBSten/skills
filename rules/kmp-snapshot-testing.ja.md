# kmp-snapshot-testing

[English](./kmp-snapshot-testing.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

Kotlin Multiplatform プロジェクトで、Kotest と Turbine を使ったスナップショット PBT (Property-Based Testing) を書くための Claude Code ルール。
スナップショットテストを触るとき、Claude Code にテストのドキュメントを先に読ませ、テンプレートから書かせる。

## インストール

```bash
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-snapshot-testing
```

## 使い方

特別な頼み方は要らない。いつもどおりスナップショットテストの追加や修正を頼めばよい。

## 何が起きるか

次のパスのファイルを変える前に、Claude Code がテストのドキュメント ([`docs/test/`](./kmp-snapshot-testing/docs/test/)) を読む。

- `**/jvmSnapshotTest/**/*.kt` (スナップショットテスト)
- `core/testing/**/*.kt` (コアのテスト基盤)
- `ui/core/testing/**/*.kt` (UI のテスト基盤)

Claude Code は新しいテストをゼロから書かず、[`docs/test/templates/`](./kmp-snapshot-testing/docs/test/templates/) の骨格をコピーして TODO を埋める。
骨格は StateHolder / ViewModel 用、ロジック・関数用、Compose UI 用の 3 つがある。

インストールすると、`.claude/rules/kmp-snapshot-testing.md` (ルール本体) と、上のドキュメント・骨格がプロジェクトに置かれる。

## 前提条件と注意

- 再インストールすると、インストールしたファイルは上書きされる。テストのドキュメントや骨格を自分で書き換えていた場合、その変更も消える
- プロジェクトにスナップショットテストの基盤がまだ無いときは、先に `dev-kmp-snapshot-testing` スキルで用意する

```bash
gh skill install tbsten/skills dev-kmp-snapshot-testing
```
