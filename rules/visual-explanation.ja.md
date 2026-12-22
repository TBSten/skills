# visual-explanation Rule

[English](./visual-explanation.md)

[Claude Code](https://docs.anthropic.com/en/docs/claude-code) 用のルール。
人間に見せる説明 (PR の本文・チケットの説明・レポート) の冒頭に、図・スクショ・動画・実際の出力など、見た目で分かるものを Claude に付けさせる。

## インストール

```bash
curl -fsSL https://rules.tbsten.me/i | bash -s -- visual-explanation
```

ルールは [`RULE.md`](./visual-explanation/RULE.md) の 1 ファイルで、`.claude/rules/visual-explanation.md` に入る。
あわせて、機械的な作業を担う [`visual-explanation` skill](../skills/visual-explanation.ja.md) を入れることを勧める。

```bash
gh skill install tbsten/skills visual-explanation
```

skill には、HTML 雛形・撮影 script・PR に SHA 固定 URL で画像を付ける script・本文の検証・PR テンプレートのセットアップが入っている。
rule は、skill が入っていればそれを使うよう Claude に指示する。

## 使い方

特別な頼み方は要らない。対象のパスを限定しないので、ルールは常に読み込まれる。
いつもどおり PR の本文・チケットの説明・人間向けのレポートを Claude に書かせると、ルールが効く。

## 何が起きるか

Claude は「何をしたか」(チケットなら「背景」) の冒頭に 1 枚目を置き、文章はその補足にする。見せ方は変更の種類で選ぶ。

| 変更・内容 | 見せ方 |
|---|---|
| 見た目・出力が変わる | Before / After を実物で並べる |
| バグ・原因の説明 | 仕組みの図 |
| 新しい API・機能 | 1 枚まとめ |
| 動くもの (CLI・UI) | 実際の実行から作った GIF / 動画 |
| 削除・移動 | 消えるもの / 残るものの図 |
| チケットの起票 | 現状と目指す姿を並べた図 |
| 数行の変更 | diff のコードブロック |
| 見た目がない | 実際の出力を `<details>` に入れる |
| CI だけ・設定だけ | 画像なし |

図は、伝えたい 1 文を決めてから描き、それを見出しにする (書けなければ図にしない)。
実際の実行から作り、モックは作らない。作り方の細かい決まり (色・幅・alt など) は [`RULE.md`](./visual-explanation/RULE.md) にある。

画像の置き場所は次のとおり。

- **PR** — PR ブランチの `.github/pr-assets/` にコミットし、次のコミットで消す。本文にはそのコミット SHA を固定した URL を書く (ブランチ名入りの URL は使わない)。1 枚 500 KB 以下が目安
- **チケット** — ツールに添付する。無理なら PR と同じく SHA 固定 URL を使う

## 前提・制約

- merge commit でマージするリポジトリでは、画像を足したコミットが main の履歴に残る。squash merge なら残らないが、URL が指すコミットは PR からしか辿れなくなる
- ルールは PR テンプレートを同梱しない。インストーラはカレントディレクトリのファイルを上書きするので、同梱すると既存のテンプレートを消してしまうからである。テンプレートは skill の [`setup-pr-template.sh`](../skills/visual-explanation/scripts/setup-pr-template.sh) が扱う
