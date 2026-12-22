# contribute-prompt

[English](./contribute-prompt.md)

プロジェクトで得た知見を一回限りのプロンプトにまとめ、[TBSten/skills](https://github.com/TBSten/skills) リポジトリに PR を出すところまでを自動で行う Claude Code スキル。
一回限りのプロンプトは raw URL で配布する Markdown の指示書で、使う人は Claude Code に貼り付けるだけで実行できる (スキルのインストールは要らない)。
セットアップや雛形の生成のように、1 回実行すれば終わる手順に向いている。

## インストール

```sh
gh skill install tbsten/skills contribute-prompt
```

## 使い方

知見を持っているプロジェクトで、Claude Code に次のように頼む。

```
知見をプロンプトとして登録して: この CI セットアップ手順
```

```
このスキャフォールド手順をワンショットプロンプトにしたい
```

## 何が起きるか

1. 今のプロジェクトの CLAUDE.md・ルール・スキル・コードベースから知見を集める
2. 知見を、それだけで完結する一回限りのプロンプトにまとめる
3. TBSten/skills の決まりとドキュメントの機械検査に沿って、プロンプト本体・詳細ドキュメント・README の一覧の行を作り、PR を出す

## 前提条件

- `git` がインストール済み
- `gh` CLI がインストール済みで、`gh auth login` で認証してある
- TBSten/skills リポジトリ (または fork) への書き込み権限がある
