# kotlin-style

[English](./kotlin-style.md)

てべすてん流の Kotlin スタイルで Kotlin / Compose のコードをレビューする Claude Code スキル。
プロジェクトに入れておきたいもの (Preview を操作できるようにする `PreviewRoot` 一式など) のうち、足りないものを調べて入れることもできる。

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

```text
このプロジェクトの setup レポートを出して
```

```text
このプロジェクトに PreviewRoot を入れて
```

対象を指定しなければ、未コミットの変更か、ベースブランチとの差分をレビューする。差分をレビューするときは、足した・変えた行だけを指摘する。

## レビューで起きること

1. 同梱の [`scripts/check_style.py`](./kotlin-style/scripts/check_style.py) が、機械で決まる違反と、確かめる必要がある候補を出す
2. AI が型や呼び出し先を見て候補を確かめ、判断の要るルールに照らしてコードを読む
3. ファイルごとに「行・ルール ID・指摘・直し方」の表で報告する

直すのは、ユーザーが求めたときだけである。
AI はルールを全部は読まない。script が対象のコードに効くルールだけを選んで本文を渡すので、コンテキストを節約できる。

## スタイルの中身

ルールは [`kotlin-style/references/rules/`](./kotlin-style/references/rules/) に 1 ファイル 1 ルールで置いてある。
分類ごとの一覧は `python3 scripts/check_style.py --list-rules` で出せる。主なものは次のとおり。

- **命名**: `const val` は PascalCase、`CoroutineScope` を `scope` と名付けない、cache の実装クラスは `InMemoryUserCache` のように保存先を名前に入れる、拡張関数のファイル名は `XxxExt.kt`
- **null と型**: `as` と `!!` を使わない、`Pair` / `Triple` で値を渡さない、状態は `sealed interface` で表す、時間は Duration リテラル
- **条件と分岐**: 比較演算子は `<` と `<=` だけ、否定形の条件を避ける、sealed / enum の `when` に `else` を書かない、`if` を 3 段以上ネストさせない
- **例外とエラー**: 標準の `check` / `require` / `error` を使わない、`first()` などクラッシュしうる API を避ける
- **関数と API の形**: 名前付き引数を基本にする、値を渡すだけのラムダは関数参照、コールバックにデフォルト値を付けない
- **コメントと KDoc**: コメントには「なぜそうしたか」を書く、日本語と英数字の間に半角スペースを入れる
- **書式とファイル**: 引数が 2 つ以上なら 1 行に 1 つ、star import を使わない、300 行で分割を検討
- **プロジェクトと保守**: `allWarningsAsErrors = true`、`println` を残さない
- **Compose の UI**: suspend しないなら `LaunchedEffect` を使わない、Preview は `PreviewRoot` で包む
- **テスト**: テストは kotest の FreeSpec で書き、テスト名は日本語で何を保証するかを書く

## setup レポート

プロジェクトに入れておきたいもののうち、足りないものを HTML の一覧にする。
一覧で項目ごとに「入れる」「あとで」「要らない」を選んでプロンプトをコピーし、AI に渡すと、選んだものが入る。
「要らない」にした項目は、次から足りないものに数えない。

調べる項目は `PreviewRoot` 一式、`allWarningsAsErrors = true`、`.editorconfig` の Kotlin 向け設定、`AndroidConfig` object、kotest の依存の 5 つである。
まだレポートを出していないプロジェクトに足りないものがあれば、レビューの報告の最後に 1 文で伝える。
選んだ結果は、プロジェクトの `.claude/kotlin-style-setup.json` に残る。

## `PreviewRoot`

Compose の Preview を、interactive preview の画面から操作できるようにする部品一式である。
Preview を `= PreviewRoot { }` で包み、引数を `stringParameter` などで渡すと、Preview の下に操作パネルが出る。
パネルで値を変えると、その場で Composable が描き直される。

```kotlin
@Preview
@Composable
private fun MyButtonPreview() = PreviewRoot {
    MyButton(
        text = stringParameter(
            default = "Click me",
            hints = listOf("Emoji" to "🎉🎉🎉"),
        ),
        enabled = booleanParameter(name = "enabled"),
        badge = stringParameter.nullable(name = "badge"),
        onClick = event(name = "onClick"),
    )
}
```

density・fontScale・RTL・背景色などは、何も書かなくてもパネルから切り替えられる。
skill はプロジェクトの Composable の引数の型を数え、要る分だけの部品をプロジェクトに置く。プロジェクトで編集したファイルは上書きしない。

<details>
<summary>書き方の一覧</summary>

| やりたいこと | 書き方 |
|---|---|
| 値を変える | `stringParameter(default = ...)`・`intParameter(default = 3, range = 0..5)` など |
| 崩れやすい値をすぐ試す | `hints = listOf("名前" to 値)` |
| null を取りうる引数に渡す | `stringParameter.nullable(...)` |
| 値と `onValueChange` の組に渡す | `stringParameter.state(...)` |
| 見せ方を選ぶ | 数値は `.slider` / `.field` / `.stepper`、候補は `.row` / `.dropdown` / `.radio` |
| コールバックが呼ばれたことを見る | `event(name = "onClick")`。引数があるものは `valueEvent(...)`・`valueEvent2(...)`・`valueEvent3(...)` |
| 呼ばれたときに Preview の状態も変える | `event(name = "onDismiss") { visible = false }` |
| 専用の `xxxParameter` (種別) が無い型に渡す | `choiceParameter(default = ..., hints = ...)`・`enumParameter(default = ...)` |
| `@PreviewParameter` の値に名前を付けて並べる | `NamedPreviewParameterProvider` を継承し、`"名前" to 値` を並べる |

</details>

## 既知の制約

- プロジェクトの CLAUDE.md や `.claude/rules/` と食い違うときは、プロジェクトの規約を優先する
- script は正規表現で読むので、型は分からない。型が要るルールは候補として出し、AI が確かめる
- `launched-effect-without-suspend` は、既知の suspend 関数の名前で判断する。プロジェクト独自の suspend 関数だけを呼ぶ `LaunchedEffect` も候補に出る
- `PreviewRoot` で引数の型を数えるときも正規表現で読む。typealias や別名 import の型は「種別が無い型」に数える
- `PreviewRoot` のダークテーマの切り替えは Android だけにある
