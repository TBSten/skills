# contribute-rule

[English](./contribute-rule.md)

プロジェクトで得た規約・ベストプラクティスを、再利用できる Claude Code rule にまとめる Claude Code スキル。
[TBSten/skills](https://github.com/TBSten/skills) リポジトリに PR を出すところまでを自動で行う。

## インストール

```sh
gh skill install tbsten/skills contribute-rule
```

## 使い方

知見を持っているプロジェクトで、Claude Code に次のように頼む。

```
この規約をルールとして登録して: Kotlin のコーディング規約
```

```
contribute rule: このプロジェクトのコミットメッセージルール
```

## 何が起きるか

1. 今のプロジェクトの CLAUDE.md・ルール・コードベースから知見を集める
2. 知見を rule の形 (RULE.md と詳細ドキュメント) にまとめる
3. TBSten/skills の決まりとドキュメントの機械検査に沿ってファイルを作り、PR を出す

## 前提条件

- `git` がインストール済み
- `gh` CLI がインストール済みで、`gh auth login` で認証してある
- TBSten/skills リポジトリ (または fork) への書き込み権限がある
