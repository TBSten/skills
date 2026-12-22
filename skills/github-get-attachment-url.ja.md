# github-get-attachment-url

[English](./github-get-attachment-url.md)

ローカルのファイル (画像・動画・文書・アーカイブなど) を GitHub にアップロードし、Issue を作らずに `user-attachments` URL を取得するスキル。

> [!WARNING]
> **Archived (2026-09)**。GitHub CLI v2.99.0 で `gh issue|pr create/edit/comment --attach <file>` が使えるようになったので、基本はそちらを使う。
> このスキルが要るのは、文書・アーカイブ (PDF, zip 等) をアップロードするときと、何も投稿せずに URL だけがほしいときに限られる。

## インストール

```sh
gh skill install tbsten/skills github-get-attachment-url
```

## 使い方

```
この PDF を GitHub にアップして URL がほしい
```

生の URL のほか、埋め込み用の Markdown も頼める。複数のファイルを一度に渡してもよい。

## 何が起きるか

1. 初回は、Playwright と Chromium を入れてよいかを確かめてから、専用のキャッシュにインストールする
2. ウィンドウを表示した Chromium で GitHub の Issue の下書きを開く。サインインしていなければ、手動のサインインを最大 5 分待つ (次回以降はそのプロファイルを使う)
3. 下書きにファイルを添付し、アップロードが終わったら生成された URL を返す。**Issue は送信しない**

ブラウザーの操作は同梱の [`scripts/run.sh`](./github-get-attachment-url/scripts/run.sh) が毎回同じ手順で行う。出力の形式は [`SKILL.md`](./github-get-attachment-url/SKILL.md) にある。

## 前提条件と注意

- Python 3.11 以上
- 対話的にサインインできる GitHub アカウント (初回とセッションが切れたときに、実際のブラウザーのウィンドウが開く)
- 初回に Playwright と Chromium をインストールするためのネットワーク接続
- アップロードしたファイルは誰でも開ける URL になる。ユーザーが明示的に頼んでいなければ、エージェントは実行前に対象ファイルを確かめる
- 機密情報・認証情報・個人情報などを含みうるファイルは、明示的な承認なしにアップロードしない
