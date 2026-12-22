# contribute-batch

[English](./contribute-batch.md)

プロジェクトで得た複数の知見を skill / rule / prompt に仕分けし、[TBSten/skills](https://github.com/TBSten/skills) リポジトリへの 1 つの PR にまとめて登録する Claude Code スキル。
種別が決まった知見を 1 つだけ登録するなら、contribute-skill / contribute-rule / contribute-prompt を使う。

## インストール

```sh
gh skill install tbsten/skills contribute-batch
```

## 使い方

知見を持っているプロジェクトで、Claude Code に次のように頼む。

```
知見をまとめて contribute して: このプロジェクトのセットアップ手順と運用規約
```

```
contribute batch: CLAUDE.md と .claude/rules/ の知見を仕分けして PR にまとめたい
```

## 何が起きるか

1. 今のプロジェクトの CLAUDE.md・ルール・スキル・コードベースから、複数の知見を集める
2. 知見ごとに skill / rule / prompt / 見送りのどれにするかを決め、表で見せてユーザーに確かめる
3. 成果物を subagent で並列に作る (最大 5 つ)
4. README の一覧の更新とセルフレビューを済ませ、1 つの PR を出す

## 前提条件

- `git` がインストール済み
- `gh` CLI がインストール済みで、`gh auth login` で認証してある
- TBSten/skills リポジトリ (または fork) への書き込み権限がある
