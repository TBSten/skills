# github-get-attachment-url

[English](./github-get-attachment-url.md)

ローカルファイルを GitHub にアップロードし、Issue を作成せずに `user-attachments` URL を取得する。

> [!WARNING]
> **Archived (2026-09)**。GitHub CLI v2.99.0 で、繰り返し指定できる `--attach` フラグ (`gh issue|pr create/edit/comment --attach <file>`) が追加された。このスキルの主な用途は gh だけで実現できるようになったので、基本は `--attach` を使う。このスキルが要るのは、`--attach` ではできない 2 つの場合だけである。1 つは文書・アーカイブ (PDF, zip 等) のアップロード、もう 1 つは何も投稿せずに `user-attachments` URL だけを取得する場合である。

## インストール

```sh
gh skill install tbsten/skills github-get-attachment-url
```

## 概要

ローカルファイル(画像・動画・文書・アーカイブなど GitHub が添付として受け付けるもの)を、誰でも開ける GitHub 上の URL に変換するスキル。同梱の Python + Playwright ランナー (毎回同じ手順で動く) が GitHub の **Issue 下書き** を開いてファイルを添付し、生成された `user-attachments` URL または Markdown を読み取る。**Issue は送信しない。** 下書きにファイルを添付した時点でアップロードされる、という挙動だけを利用する。

AI エージェントはブラウザー操作を自分で組み立てず、同梱ランナーを実行するだけである。そのため結果は再現でき、その場で書いた自動化のようにページの変更で挙動がぶれることがない。

## 使うタイミング

- 「このファイルを GitHub にアップして URL がほしい」
- 「この画像 / 動画 / PDF の添付 URL がほしい」
- 「ローカルのスクショを GitHub 上のリンクにしたい」
- 「このファイルを埋め込む Markdown がほしい」
- 「Issue を作らずに user-attachments URL を取得したい」

## 仕組み

1. [`scripts/run.sh`](./github-get-attachment-url/scripts/run.sh) が Python 3.11+ を検出し、初回に Playwright `1.61.0` + Chromium を専用のユーザーキャッシュ(`$XDG_CACHE_HOME/github-get-attachment-url`)へインストールする。ただしインストールは `--allow-install` を渡したときだけ行う。渡さずに初回実行すると、`setup_required` を返して確認を求める。
2. [`scripts/upload.py`](./github-get-attachment-url/scripts/upload.py) がウィンドウを表示した Chromium で `https://github.com/TBSten/actions-test/issues/new` を開き、GitHub への手動サインインを最大 5 分待つ (プロファイルはローカルに保存し、次回以降も使う)。サインインできたら、各ファイルを Issue の下書きに添付してアップロードの完了を待つ。
3. 結果の判定には stdout に出る JSON だけを使い、画面上のブラウザーの状態は見ない。

## 使い方

```sh
"$SKILL_ROOT/scripts/run.sh" --format direct_url "/absolute/path/to/file"
```

- `--format direct_url`(既定)は生の添付 URL を、`--format markdown` は Markdown スニペットを返す。
- 1 件以上の絶対パスを、それぞれ引用符で囲んで個別の引数として渡す。
- ランナーが `setup_required` を返したときだけ、先頭に `--allow-install` を一度付けて再実行する。

## 出力(stdout の JSON)

| status | 意味 |
|---|---|
| `ok=true`(`status=completed`) | `results[]` に `{ file, url }` または `{ file, markdown }`。`issue_created` は常に `false`。 |
| `setup_required` | Playwright + Chromium の初回インストールが必要。`--allow-install` を付けて再実行。 |
| `python_required` | Python 3.11+ が使えない。 |
| `login_timeout` | 開いたブラウザーで GitHub にサインインしてから再実行。 |
| `ui_changed` / `upload_timeout` / `upload_failed` | GitHub の UI が変わったか、アップロードがタイムアウト・失敗した。`diagnostic` にスクリーンショットのパスが入ることがある。 |

## 前提条件

- Python 3.11 以上
- 対話的にサインインできる GitHub アカウント(初回 / セッション失効時に実ブラウザーのウィンドウが開く)
- 初回に Playwright + Chromium をインストールするためのネットワーク接続

## 安全性

- ファイルのアップロードは外部送信である。ユーザーがアップロードを明示的に頼んでいなければ、エージェントは実行前に対象ファイルをユーザーに確認する。
- 機密情報・認証情報・個人識別情報・金融/医療/法務/人事情報を含む可能性があるファイルは、明示的な承認なしにアップロードしない。
- ランナーは Issue を作成しない。エージェントは完了報告に `issue_created: false` を含める。

## セルフテスト

Markdown 差分抽出と URL 抽出ロジックを検証する、依存不要のセルフテストを同梱している:

```sh
sh scripts/run.sh --self-test   # -> {"ok": true, "status": "self_test_passed"}
```
