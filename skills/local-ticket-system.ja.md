# local-ticket-system

[English](./local-ticket-system.md)

作業中のタスク・バグ・大きな目標を、`.local/ticket/` に Markdown のチケットとして管理するスキル。
`.local/` は Git の管理対象外にするので、リポジトリの履歴を汚さずに気軽に使える。言語・フレームワークは問わない。

## インストール

```sh
gh skill install tbsten/skills local-ticket-system
```

## 使い方

```
チケットシステムを導入して
```

```
ログイン画面が真っ白になるバグのチケットを作成して
```

最初の依頼で `.local/ticket/` とテンプレートを作り、`.gitignore` に `.local/` を足す。
あとはチケットの作成・完了・先送りを頼むと、AI が種類・タイトル・本文を決め、連番やファイルの移動は同梱の script が行う。

## チケットの種類

| 種類 | 用途 | ファイル名 |
|------|------|------|
| task | 1 回の作業セッションで終わる作業。チェックリストで進める | `task-{NNN}-{slug}.md` |
| bug | 1 つの不具合の記録と修正。再現手順と修正候補を書く | `bug-{NNN}-{slug}.md` |
| chapter | 複数の task / bug をまとめる上位の目標。スコープ・動機・分割計画を書く | `chapter-{slug}.md` |

タイトルの先頭には絵文字を付ける (例: `✨ ログイン機能の追加`、`🐛 null pointer in user lookup`)。一覧で種類をひと目で見分けられる。

## チケットの進み方

チケットは状態に合わせてディレクトリを移る。

```
.local/ticket/
├── task-xxx-*.md / bug-xxx-*.md / chapter-*.md   # 作業中
├── done/       # 実装・commit が済んだ task / bug
├── closed/     # 動作確認まで済んだ task / bug
├── archived/   # 子チケットがすべて終わった chapter
└── deferred/   # 意図的に先送りしたもの
```

`deferred/` へ移すときは、先送りの理由と再着手のきっかけを書く欄がチケットの末尾に足される。
再着手するときは `deferred/` から `.local/ticket/` 直下に戻す。

## 前提条件

- Git 管理されたプロジェクト
