# visual-explanation

[English](./visual-explanation.md)

PR の本文・チケット (GitHub issue / Notion / Linear など) の説明・レポートに、文章を読む前に要点が分かる図・スクショ・実際の出力を付けるスキル。
図は同梱の HTML 雛形で描いて PNG に撮り、PR には SHA 固定の URL で貼る。

![同梱の HTML 雛形で描いた例](./visual-explanation-example.png)

## インストール

skill と、方針 (いつ・何を見せるか) を持つ [`visual-explanation` rule](../rules/visual-explanation.ja.md) を両方入れる。
rule は Claude Code のどのセッションでも自動で読み込まれるので、頼まなくても PR やチケットに図を付けるようになる。

```sh
gh skill install tbsten/skills visual-explanation
```

```sh
curl -fsSL https://rules.tbsten.me/i | bash -s -- visual-explanation
```

## 使い方

```
この PR に Before / After のスクショを付けて
```

最初の 1 回は、PR テンプレートに「1 枚目に図を置く」枠を入れるよう頼む (`PR テンプレートに図の枠を入れて`)。
既存のテンプレートがあれば、上書きせずに足すべき snippet を出す。

## 何が起きるか

1. **選ぶ** — 変更の種類に合わせて見せ方を選ぶ (Before / After・タイムライン・1 枚まとめ・GIF・diff・`<details>` の出力・なし)
2. **描く** — 1 枚ごとに伝えたい 1 文を決め、[`assets/template.html`](./visual-explanation/assets/template.html) に実際の実行結果・実データから描く
3. **撮る** — headless の Chrome で、section ごとにライト / ダークの PNG を撮る。画面収録できない環境では、実ログを 1 コマずつ描いて GIF にする
4. **添付する** — 画像を PR ブランチに一度だけコミットして次のコミットで消し、SHA 固定の URL を作る。画像は最終的なツリーに残らない
5. **検証する** — 本文に図があるか、最初の図が「何をしたか」/「背景」の節にあるか、alt や URL の形が正しいかを検査する

見せ方ごとの部品と 1 枚の作り方は [`references/formats.md`](./visual-explanation/references/formats.md)、script の入出力は [`SKILL.md`](./visual-explanation/SKILL.md) にある。

## 前提条件と制約

- 撮影には Chrome / Chromium が要る (npm パッケージは要らない)。見つからないときは `CHROME_PATH` に実行ファイルのパスを入れる
- GIF を作るには ffmpeg が要る
- 添付の script は、次のどれかに当てはまると何もせずに終了する
  - ブランチが `main` / `master` / `develop`、または detached HEAD
  - ほかにステージ済みの変更がある
  - ファイル名に `[A-Za-z0-9._-]` 以外の文字がある
  - 入力どうし、または `.github/pr-assets/` の既存ファイルと名前が衝突する
- CI だけ・設定だけの変更など、画像が要らない変更では図を付けなくてよい
