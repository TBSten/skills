---
name: kotlin-style
description: >
  てべすてん流の Kotlin スタイル (as と !! を使わない、標準の require / check / error を使わない、
  sealed の when に else を書かない、名前付き引数を基本にする、sealed より関数で dispatch する、
  suspend しない LaunchedEffect を使わない、kotest FreeSpec など) で Kotlin / Compose のコードをレビューする。
  機械で決まる違反は同梱 script が検出し、判断が要るものは、対象のコードに効くルールだけを script が選んで出し、それを基準に読んで指摘する。
  差分 (PR・ブランチ・未コミット) か指定したファイルを対象にし、指摘にはルール ID を付ける。
  プロジェクトの setup も行う。入れておきたいもの (PreviewRoot 一式・allWarningsAsErrors・.editorconfig・AndroidConfig object・kotest) のうち
  足りないものを script が調べて HTML のレポートにし、ユーザーがレポートで選んでコピーしたプロンプトを受け取って入れる。
  PreviewRoot 一式は、Compose の Preview の引数を interactive preview のパネルから変えられるようにする部品 (stringParameter など) である。
  Use when requested: "Kotlin のスタイルをレビューして", "てべすてん流でレビュー", "kotlin style review",
  "この Kotlin コードの書き方を見て", "スタイル違反を探して", "コーディング規約に沿っているか見て", "Compose のコードをレビュー",
  "PreviewRoot を入れて", "Preview をパネルから操作できるようにして", "xxxParameter を足して", "PreviewRoot を更新して",
  "setup レポートを出して", "このプロジェクトに足りないものを調べて", "kotlin-style skill の setup を実行して".
metadata:
  status: WIP
  group: Kotlin / Android アプリ開発
  dev-kotlin-android-app: always
---

# kotlin-style

てべすてん流の Kotlin スタイルで Kotlin / Compose のコードをレビューする。プロジェクトに入れておきたいもの (`PreviewRoot` 一式など) の setup も行う。

頼まれたことで、読むものが変わる。該当する行のものだけを読み、他の行のファイルは読まない。

| 頼まれたこと | 読むもの |
|---|---|
| コードのレビュー (指定が無ければこれ) | この下の Step 1〜4 |
| 足りないものの一覧 (setup レポート) が欲しい・「kotlin-style skill の setup を実行して。」で始まる依頼 | `${CLAUDE_SKILL_DIR}/references/setup/report.md` |
| `PreviewRoot` を入れる・種別の tier を足す・同梱の一式の更新を取り込む | `${CLAUDE_SKILL_DIR}/references/preview-root/setup.md` |
| 種別 (`xxxParameter`) や Environment の control を足す | `${CLAUDE_SKILL_DIR}/references/preview-root/add-parameter.md` |
| 同じ形の Preview を自動生成したい | `${CLAUDE_SKILL_DIR}/references/preview-root/generate-proposal.md` |

レビューの基準は `${CLAUDE_SKILL_DIR}/references/rules/` に 1 ファイル 1 ルールで置いてあり、ファイル名がルール ID になっている。全部を読まず、Step 2 の script が選んだものだけを読む。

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

script を読解・書き換え・再実装せず、そのまま実行する。1 回の実行で、違反の検出と、読むべきルールの本文がまとめて出る。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/check_style.py --show-rules <パス...>
python3 ${CLAUDE_SKILL_DIR}/scripts/check_style.py --show-rules --diff <BASE> --repo <リポジトリ>
```

- ルールは `references/rules/<ルール ID>.md` に 1 ファイル 1 ルールで置いてあり、frontmatter に `tags` (general / compose / test / library)・`category` (人が読む一覧用の分類で、どれを読むかには使わない)・`detect` (script / candidate / review) を持つ
- script は対象のコードからタグを判定し (Compose の import → compose、テストのパス → test、近くの build ファイルに `explicitApi()` → library)、そのタグの `review` ルールと、発火した `candidate` ルールの本文だけを出す。`references/rules/` の他のファイルは読まない
- 対象がライブラリなのに `library` タグが付かなかったときは、`--library` を付けて再実行する
- 最終行の手前に `SETUP kotlin-style: due=<数> (<項目>) … project=<path>` が出ることがある。このプロジェクトに setup レポートをまだ出していない (か、skill が更新された) うえで、入れておきたいものが足りないという知らせで、Step 4 で伝える
- 最終行の `OK kotlin-style-check: files=… findings=… tags=… read=…` で、何を見たかを確かめる。終了コード 2 は使い方の誤りで、stderr の指示に従って直す
- `files=0` なら、対象に Kotlin ファイルが無い。対象の決め方 (パス・BASE) を見直し、それでも 0 ならそう報告して終える
- `--diff` が git のエラーで止まったら、BASE を `git fetch` してから再実行する。git リポジトリでなければ、変更されたファイルのパスを指定して実行する

## Step 3: 指摘を確定する

- severity `error` はそのまま違反として扱う。ただしコメント・文字列の解析を誤った明らかな誤検出は外す
- severity `check` は候補。出力されたそのルールの本文にある確かめ方で確かめ、違反のものだけ残す
- 出力された `review` ルールの本文を基準に、対象のコードを読んで違反を探す。特に `named-arguments` と `prefer-function-over-sealed-dispatch` は script では見つからないので必ず見る
- プロジェクトの CLAUDE.md や `.claude/rules/` がルールと食い違うときは、プロジェクトの規約を優先し、食い違いがあったことを報告に書く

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
- script が `SETUP` の行を出していたら、報告の最後に 1 文だけ足す: このプロジェクトに入れておきたいものが `due` の数だけ足りないことと、「setup レポートを出して」と頼めば一覧を出せること。setup は頼まれるまで始めない
- ユーザーが直すことを求めたときだけコードを直す。直したら Step 2 の script をもう一度実行し、`error` が消えたことを確かめる
