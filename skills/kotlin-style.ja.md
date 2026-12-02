# kotlin-style

[English](./kotlin-style.md)

てべすてん流の Kotlin スタイルで Kotlin / Compose のコードをレビューする Claude Code スキル。
機械で決まる違反は同梱の Python script が検出し、型や意図の判断が要るものは AI がスタイルの基準を読んで指摘する。

## インストール

```sh
gh skill install tbsten/skills kotlin-style
```

前提: `python3` (3.9 以上。標準ライブラリのみ使用)、差分をレビューするときは `git`

## 使い方

```text
この PR の Kotlin をてべすてん流のスタイルでレビューして
```

```text
ui/home/ 以下の Kotlin の書き方をチェックして
```

対象を指定しなければ、未コミットの変更か、ベースブランチとの差分をレビューする。差分をレビューするときは、足した・変えた行だけを指摘する。

## 何をするか

1. 対象 (ファイル・ディレクトリ・差分) を決める
2. `scripts/check_style.py` を実行し、機械で決まる違反と、確かめが要る候補を集める
3. 候補を型や呼び先を見て確定し、script で見ないルールはコードを読んで判断する
4. ファイルごとに「行・ルール ID・指摘・直し方」の表で報告する

直すのは、ユーザーが求めたときだけである。

## スタイルの中身

基準は [`kotlin-style/references/style.md`](./kotlin-style/references/style.md) にある。主なルールは次のとおり。

| ルール ID | 内容 | 検出 |
|---|---|---|
| `no-unsafe-cast` | `as` を使わず `as? ?: throw <専用の例外>` にする | script |
| `no-not-null-assertion` | `!!` を使わない | script |
| `no-std-precondition` | 標準の `check` / `require` / `error` を使わない。スコープ内で自前定義した `require` は可 | script |
| `no-newline-concat` | 複数行の文字列は `trimIndent()` か `buildString` で書く | script |
| `no-star-import` | star import を使わない | script |
| `final-newline` | ファイルの最終行は必ず改行で終える | script |
| `const-pascal-case` | `const val` は PascalCase で書く (`MaxRetryCount`) | script |
| `file-long` / `file-too-long` | 300 行で分割を検討、500 行で分割 | script |
| `no-else-on-sealed-when` | sealed / enum の `when` に `else` を書かない | script (候補) |
| `launched-effect-without-suspend` | suspend しないなら `LaunchedEffect` を使わない | script (候補) |
| `named-arguments` | 名前付き引数を基本にする。迷ったら付ける | レビュー |
| `prefer-function-over-sealed-dispatch` | sealed + `when` の網羅性を活かさないなら関数にする | レビュー |
| `kotest-free-spec` | テストは kotest の FreeSpec。テスト名は日本語で何を保証するか | レビュー |

ほかに、式本体・早期 return・コメントは理由だけ・最小の可視性・ライブラリの専用例外と KDoc などがある。

「script (候補)」は、型や呼び先を見ないと決まらないものである。script は候補として出し、AI が確かめてから指摘にする。
たとえば `else` は、`when` の主語が sealed 型や enum のときだけ違反になる。

## 同梱ファイル

| ファイル | 役割 |
|---|---|
| `SKILL.md` | レビューの手順 |
| `references/style.md` | スタイルの基準 (ルール ID・対象・検出方法・例) |
| `scripts/check_style.py` | 機械で決まる違反と候補を検出する (`--json`・`--diff BASE` に対応) |
| `scripts/test_check_style.py` | script のテスト (`python3 -m unittest`) |

## 既知の制約

- script は正規表現で読むので、型は分からない。型が要るルールは候補として出し、AI が確かめる
- `launched-effect-without-suspend` は、既知の suspend 関数の名前で判断する。プロジェクト独自の suspend 関数だけを呼ぶ `LaunchedEffect` も候補に出る
- プロジェクトの CLAUDE.md や `.claude/rules/` と食い違うときは、プロジェクトの規約を優先する
