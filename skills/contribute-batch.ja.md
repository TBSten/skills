# contribute-batch

[English](./contribute-batch.md)

プロジェクトで得た複数の知見を skill / rule / prompt に仕分けし、[TBSten/skills](https://github.com/TBSten/skills) リポジトリへ 1 つの PR としてまとめて登録するための Claude Code スキル。

## インストール

```sh
gh skill install tbsten/skills contribute-batch
```

## 概要

このスキルは、複数の作業を取りまとめるオーケストレータとして動く。今のプロジェクトから複数の知見を集め、それぞれを skill / rule / prompt に仕分ける (見送るものもある)。成果物は並列の subagent でまとめて作り、TBSten/skills リポジトリへの 1 つの PR にする。種別が決まった成果物を 1 つ登録するだけなら、contribute-skill / contribute-rule / contribute-prompt を使う。

## 使い方

スキルを入れたら、知見を持っているプロジェクトで Claude Code に次のように一括登録を頼む。

```
知見をまとめて contribute して: このプロジェクトのセットアップ手順と運用規約
```

```
contribute batch: CLAUDE.md と .claude/rules/ の知見を仕分けして PR にまとめたい
```

## 実行内容

1. 今のプロジェクトの CLAUDE.md・ルール・スキル・コードベースから複数の知見を **集める**
2. 知見ごとに skill / rule / prompt / 見送りのどれにするかを **仕分け**、結果を表で見せてユーザーに確認する
3. 同梱の [`scripts/setup-workspace.sh`](./contribute-batch/scripts/setup-workspace.sh) で **作業場所を用意する** (clone と作業ブランチの作成。何度実行しても結果は同じ)
4. 成果物ごとに subagent を最大 5 つ **並列で起動**し、それぞれが TBSten/skills の contribute ガイドに従って成果物を作る
5. README の更新、セルフレビュー (ドキュメントの機械検査 [`scripts/docs-check/check.sh`](../scripts/docs-check/check.sh) を含む)、意味のまとまりごとの commit を経て、**1 つの PR を作る**

## 前提条件

- `git` がインストール済み
- `gh` CLI がインストール済みで、`gh auth login` で認証してある
- TBSten/skills リポジトリ (または fork) への書き込み権限がある
