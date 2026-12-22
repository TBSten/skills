# contribute-skill

[English](./contribute-skill.md)

プロジェクトの知見を [TBSten/skills](https://github.com/TBSten/skills) リポジトリに登録するための Claude Code スキル。

## インストール

```sh
gh skill install tbsten/skills contribute-skill
```

## 概要

プロジェクトで得た知見・パターン・ワークフローを、再利用できる Claude Code スキルの形にまとめる。そこから TBSten/skills リポジトリに PR を出すところまでを自動で行う。

## 使い方

スキルを入れたら、知見を持っているプロジェクトで Claude Code に次のように頼む。

```
知見をスキルリポジトリに登録して: Kotlin Coroutines のエラーハンドリングパターン
```

```
このプロジェクトのテスト戦略をスキル化したい
```

## 実行内容

1. 今のプロジェクトの CLAUDE.md・ルール・スキル・コードベースから知見を **集める**
2. 知見をスキルの形式に **整理する**
3. TBSten/skills を一時ディレクトリに **clone する**
4. TBSten/skills の決まりに従ってスキルのファイルを **作り**、ドキュメントの機械検査 ([`scripts/docs-check/check.sh`](../scripts/docs-check/check.sh)) を通す
5. TBSten/skills に **PR を作る**

## 前提条件

- `git` がインストール済み
- `gh` CLI がインストール済みで、`gh auth login` で認証してある
- TBSten/skills リポジトリ (または fork) への書き込み権限がある
