# contribute-prompt

[English](./contribute-prompt.md)

プロジェクトの知見を [TBSten/skills](https://github.com/TBSten/skills) リポジトリに一回限りのプロンプトとして登録するための Claude Code スキル。

## インストール

```sh
gh skill install tbsten/skills contribute-prompt
```

## 概要

プロジェクトで得た知見を一回限りのプロンプトの形にまとめ、TBSten/skills リポジトリに PR を出すところまでを自動で行う。一回限りのプロンプトとは、raw URL で配布する Markdown の指示書である。使う人は Claude Code に貼り付けるだけで実行でき、スキルのインストールは要らない。セットアップや雛形の生成 (スキャフォールド) のように、1 回実行すれば終わる手順に向いている。

## 使い方

スキルを入れたら、知見を持っているプロジェクトで Claude Code に次のように頼む。

```
知見をプロンプトとして登録して: この CI セットアップ手順
```

```
このスキャフォールド手順をワンショットプロンプトにしたい
```

## 実行内容

1. 今のプロジェクトの CLAUDE.md・ルール・スキル・コードベースから知見を **集める**
2. 知見を、それだけで完結する一回限りのプロンプトに **整理する**
3. TBSten/skills を一時ディレクトリに **clone する**
4. TBSten/skills の決まりに従って `prompts/<name>/PROMPT.md`・詳細ドキュメント・README の一覧表の行を **作り**、ドキュメントの機械検査 ([`scripts/docs-check/check.sh`](../scripts/docs-check/check.sh)) を通す
5. TBSten/skills に **PR を作り**、タイトルと本文の書式を確かめる

## 前提条件

- `git` がインストール済み
- `gh` CLI がインストール済みで、`gh auth login` で認証してある
- TBSten/skills リポジトリ (または fork) への書き込み権限がある
