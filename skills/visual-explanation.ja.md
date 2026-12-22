# visual-explanation

[English](./visual-explanation.md)

**人間に見せる説明には、最初の 1 枚で要点が分かるものを付ける**スキル。PR の本文・チケット
(GitHub issue / Notion / Linear など) の説明・レポートに、文章を読む前に分かる図・スクショ・実際の出力を付ける。

![同梱の HTML 雛形で描いた例](./visual-explanation-example.png)

## インストール

```sh
gh skill install tbsten/skills visual-explanation
```

方針 (いつ・何を見せるか) を持つ [`visual-explanation` rule](../rules/visual-explanation.ja.md) と組み合わせて使う。
rule は Claude Code のどのセッションでも自動で読み込まれる。

```sh
curl -fsSL https://rules.tbsten.me/i | bash -s -- visual-explanation
```

## rule と skill に分けている理由

| 中身 | 種類 | 理由 |
|---|---|---|
| 変更の種類ごとの見せ方・作り方・画像の置き場所 | rule | ユーザーが頼まなくても、どのセッションでも効かせたい |
| HTML 雛形・撮影・PR への添付・本文の検証 | skill ([`scripts/`](./visual-explanation/scripts/)) | 毎回同じ手順なので、文章でなく script にする |
| PR テンプレートへの枠の追加 | skill のセットアップ | 既存テンプレートとのマージは判断が要る。rule のインストーラだと上書きしてしまう |

この rule と skill は、ある別のプロジェクトで Claude のプロジェクトメモリにだけ書かれていた運用を持ち出したものである。
メモリが消えたり作業が別の環境に移ったりすると運用が止まるおそれがあるので、リポジトリに書く形にしている。

## 流れ

| ステップ | やること |
|---|---|
| セットアップ (1 回) | rule を入れ、[`scripts/setup-pr-template.sh`](./visual-explanation/scripts/setup-pr-template.sh) で PR テンプレートを作る (既存のテンプレートがあれば、そこへ足す snippet を出す) |
| 1. 選ぶ | rule の表から見せ方を選ぶ (Before / After・タイムライン・1 枚まとめ・GIF・diff・`<details>` の出力・なし)。描く部品は [`references/formats.md`](./visual-explanation/references/formats.md) |
| 2. 描く | 1 枚ごとに伝えたい 1 文と型を決める ([`references/formats.md`](./visual-explanation/references/formats.md) の「1 枚の作り方」)。[`assets/template.html`](./visual-explanation/assets/template.html) をリポジトリの外にコピーし、1 枚ごとに `<section id>` を書く。中身は実際の実行結果・実データから作る |
| 3. 撮る | [`scripts/capture.mjs`](./visual-explanation/scripts/capture.mjs) が section ごとにライト / ダークを幅 420px・scale 3 で撮る。見出しが無い・複数ある・40 文字を超える場合と、横にはみ出す場合は `WARN:` を出す。画面収録できない環境 (クラウドなど) では実ログを 1 コマずつ描いて [`scripts/make-gif.sh`](./visual-explanation/scripts/make-gif.sh) で GIF にする |
| 4. 添付する | [`scripts/attach-pr-assets.sh`](./visual-explanation/scripts/attach-pr-assets.sh) が画像を `.github/pr-assets/` にコミットし、次のコミットで消し、SHA 固定 URL を出す (公開: `raw.githubusercontent.com`、非公開: `blob/<sha>/...?raw=true`) |
| 5. 検証する | [`scripts/check-body.mjs`](./visual-explanation/scripts/check-body.mjs) が本文を検査し、次のどれかに当たると NG にする。図や画像が無い (コードブロックは ```` ```diff ```` だけ数える)、最初の図が「何をしたか」/「背景」の節に無い、alt が無いかファイル名のまま、URL が SHA でなくブランチ名を指す、URL の形が混在している |

## スクリプト

| script | 入力 | 出力 |
|---|---|---|
| `capture.mjs <html> <out-dir> [--width] [--scale] [--schemes]` | `<section id>` を持つ HTML | `OK` + PNG の JSON 一覧 + `WARN:` 行 |
| `make-gif.sh [--delay] [--width] <out.gif> <frame.png>...` | `capture.mjs` で撮った連番のコマ (ffmpeg が必要) | `OK`・GIF のパスとサイズ (500 KB 超で警告) |
| `attach-pr-assets.sh [--visibility] [--push] <file>...` | PNG (PR ブランチで実行) | `OK`・SHA・Markdown の画像行 |
| `setup-pr-template.sh [<repo-root>]` | リポジトリ | テンプレートごとに `CREATED` / `ALREADY` / `NEEDS_MERGE` (`PULL_REQUEST_TEMPLATE/` ディレクトリも対象) + snippet |
| `check-body.mjs [--no-visual] <body.md \| ->` | PR / チケットの本文 | `OK` か `NG:` 行 (終了コード 1) |

`attach-pr-assets.sh` は、次のどれかに当てはまると何もせずに終了する。

- ブランチが `main` / `master` / `develop`、または detached HEAD
- ほかにステージ済みの変更がある
- ファイル名に `[A-Za-z0-9._-]` 以外の文字がある
- 入力どうし、または `.github/pr-assets/` の既存ファイルと名前が衝突する

CI だけ・設定だけの変更 (見せ方の表で画像なしでよいもの) は `check-body.mjs` に `--no-visual` を付ける。
`capture.mjs` は Chrome / Chromium の headless コマンドだけで撮る (npm パッケージは要らない)。
Chrome が見つからないときは `CHROME_PATH` に実行ファイルのパスを入れる。

## ファイル

```
visual-explanation/
├── SKILL.md
├── references/formats.md            # 見せ方ごとの雛形の部品・1 枚の作り方・実ログから GIF を作る手順
├── assets/
│   ├── template.html                # ライト / ダークのトークン・比較・タイムライン・コード・手順・推奨度・横棒・結論
│   └── pull_request_template.md     # setup-pr-template.sh が使う
└── scripts/
    ├── capture.mjs
    ├── make-gif.sh
    ├── attach-pr-assets.sh
    ├── setup-pr-template.sh
    └── check-body.mjs
```
