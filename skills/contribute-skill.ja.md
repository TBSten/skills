# contribute-skill

[English](./contribute-skill.md)

プロジェクトで得た知見・パターン・ワークフローを、再利用できる Claude Code スキルにまとめる Claude Code スキル。
[TBSten/skills](https://github.com/TBSten/skills) リポジトリに PR を出すところまでを自動で行う。

## インストール

```sh
gh skill install tbsten/skills contribute-skill
```

## 使い方

知見を持っているプロジェクトで、Claude Code に次のように頼む。

```
知見をスキルリポジトリに登録して: Kotlin Coroutines のエラーハンドリングパターン
```

```
このプロジェクトのテスト戦略をスキル化したい
```

## 何が起きるか

1. 今のプロジェクトの CLAUDE.md・ルール・スキル・コードベースから知見を集める
2. 知見をスキルの形にまとめる
3. TBSten/skills の決まりとドキュメントの機械検査に沿ってファイルを作り、PR を出す

## 前提条件

- `git` がインストール済み
- `gh` CLI がインストール済みで、`gh auth login` で認証してある
- TBSten/skills リポジトリ (または fork) への書き込み権限がある
