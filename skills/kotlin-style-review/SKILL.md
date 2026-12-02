---
name: kotlin-style-review
description: >
  てべすてん流の Kotlin スタイル (as と !! を使わない、標準の require / check / error を使わない、
  sealed の when に else を書かない、名前付き引数を基本にする、sealed より関数で dispatch する、
  suspend しない LaunchedEffect を使わない、kotest FreeSpec など) で Kotlin / Compose のコードをレビューする。
  機械で決まる違反は同梱 script が検出し、型や意図の判断が要るものは references/style.md の基準で読んで指摘する。
  差分 (PR・ブランチ・未コミット) か指定したファイルを対象にし、指摘にはルール ID を付ける。
  Use when requested: "Kotlin のスタイルをレビューして", "てべすてん流でレビュー", "kotlin style review",
  "この Kotlin コードの書き方を見て", "スタイル違反を探して", "Kotlin の書き方をチェック",
  "コーディング規約に沿っているか見て", "Compose のコードをレビュー".
metadata:
  status: Experimental
  group: Kotlin / Android アプリ開発
---

# kotlin-style-review

てべすてん流の Kotlin スタイルで Kotlin / Compose のコードをレビューする。基準は `${CLAUDE_SKILL_DIR}/references/style.md` で、各ルールの見出しがルール ID になっている。

## Step 1: 対象を決める

ユーザーの指示から対象を決める。

| 指示 | 対象 |
|---|---|
| ファイル・ディレクトリを指定 | そのパス |
| PR・ブランチ・「変更をレビュー」 | ベースブランチとの差分 (`git merge-base HEAD <ベース>` を BASE にする。ベースは PR の base、分からなければ `origin/main`) |
| 未コミットの変更 | `HEAD` を BASE にする |
| 指定なし | 未コミットの変更があればそれ、無ければベースブランチとの差分 |

差分が対象のときは、差分で足した・変えた行だけを指摘する。既存のコードの違反は、ユーザーが求めたときだけ指摘する。

## Step 2: script を実行する

script を読解・書き換え・再実装せず、そのまま実行する。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/check_style.py --json <パス...>
python3 ${CLAUDE_SKILL_DIR}/scripts/check_style.py --json --diff <BASE> --repo <リポジトリ>
```

- 出力は `{"files": N, "findings": [{rule, path, line, message, snippet, severity}]}`。終了コード 2 は使い方の誤りで、stderr の指示に従って直す
- severity `error` はそのまま違反として扱う。ただしコメント・文字列の解析を誤った明らかな誤検出は外す
- severity `check` は候補。`style.md` の該当ルールにある「候補を確定するとき」の手順で確かめ、違反のものだけ残す (例: `no-else-on-sealed-when` は主語の型が sealed / enum か、`launched-effect-without-suspend` は中の呼び出しが suspend 関数でないか)
- `no-std-precondition` は、呼び先がプロジェクトの自前定義 (スコープ内の `require` など) なら外す
- `files` が 0 なら、対象に Kotlin ファイルが無い。対象の決め方 (パス・BASE) を見直し、それでも 0 ならそう報告して終える
- `--diff` が git のエラーで止まったら、BASE を `git fetch` してから再実行する。git リポジトリでなければ、変更されたファイルのパスを指定して実行する

## Step 3: script で見ないルールを読む

`references/style.md` を読み、検出が `レビュー` のルールで対象のコードを読む。特に次は script では見つからないので必ず見る。

- `named-arguments`: 意味の読み取れない位置引数 (`true` / `null` / 数値リテラル、同じ型が並ぶ引数) を優先して指摘する
- `prefer-function-over-sealed-dispatch`: sealed 型が 1 箇所の `when` で振り分けられるだけになっていないか
- `dedicated-exception`・`kdoc-public`・`minimal-visibility`: 対象がライブラリのときだけ
- `kotest-free-spec`: テストコードがあるとき

書式 (`ktlint-editorconfig`・`composable-pascal-case`) は手で指摘しない。プロジェクトに ktlint があれば、その実行結果を添えるだけにする。

プロジェクトの CLAUDE.md や `.claude/rules/` が `style.md` と食い違うときは、プロジェクトの規約を優先し、食い違いがあったことを報告に書く。

## Step 4: 報告する

ファイルごとにまとめ、1 指摘 1 行の表で報告する。

```markdown
## path/to/File.kt

| 行 | ルール | 指摘 | 直し方 |
|---|---|---|---|
| 42 | no-unsafe-cast | `this as Foo` が失敗すると ClassCastException になる | `as? Foo ?: throw FooUnsupportedException(...)` |
```

- 同じルールの指摘が 1 ファイルに 10 件を超えたら、代表の 3 件だけを表に載せ、残りは行番号の列挙にする
- 最後に、ルール ID ごとの件数と、script の候補から外したものの数と理由を 1〜2 行で書く
- 指摘が無ければ「違反なし」と、見た範囲 (ファイル数・差分の BASE) を書く
- ユーザーが直すことを求めたときだけコードを直す。直したら Step 2 の script をもう一度実行し、`error` が消えたことを確かめる
