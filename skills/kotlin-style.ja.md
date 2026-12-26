# kotlin-style

[English](./kotlin-style.md)

てべすてん流の Kotlin スタイルで Kotlin / Compose のコードをレビューする Claude Code スキル。
機械で決まる違反は同梱の Python script が検出し、型や意図の判断が要るものは AI がスタイルの基準を読んで指摘する。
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

## 何をするか

1. 対象 (ファイル・ディレクトリ・差分) を決める
2. [`scripts/check_style.py`](./kotlin-style/scripts/check_style.py) を実行し、機械で決まる違反と確かめが要る候補を集め、対象のコードに効くルールの本文を受け取る
3. 候補を型や呼び先を見て確定し、受け取ったルールでコードを読んで判断する
4. ファイルごとに「行・ルール ID・指摘・直し方」の表で報告する

直すのは、ユーザーが求めたときだけである。

## スタイルの中身

基準は [`kotlin-style/references/rules/`](./kotlin-style/references/rules/) に 1 ファイル 1 ルールで置いてある。ルールは frontmatter の `category` で分類してあり、`python3 scripts/check_style.py --list-rules` で分類ごとの一覧を出せる。

### 命名

| ルール ID | 内容 | 検出 |
|---|---|---|
| `const-pascal-case` | `const val` は PascalCase で書く (`MaxRetryCount`) | script |
| `consistent-terms` | 同じ意味の語は 1 つにまとめ、無関係な 2 か所で同じ語を使い回さない | レビュー |
| `conditional-transform-if` | 条件付きで変換する拡張は `mapIf` のように標準関数名に `If` を付ける | レビュー |
| `coroutine-scope-name` | `CoroutineScope` を `scope` と名付けず、`coroutineScope` か役割の名前 (`applicationScope`) にする | script |
| `extension-file-name` | 拡張関数のファイル名は `XxxExt.kt` にそろえ、`Extension` は使わない | script |
| `no-redundant-suffix` | `XxxValue`・`XxxIfNeeded` のような冗長な接尾辞を付けない | script (候補) |

### null と型

| ルール ID | 内容 | 検出 |
|---|---|---|
| `no-unsafe-cast` | `as` を使わず `as? ?: throw <専用の例外>` にする | script |
| `no-not-null-assertion` | `!!` を使わない | script |
| `no-pair-triple` | 複数の値を `Pair` / `Triple` で渡さない | script |
| `prefer-sealed-interface` | 閉じた分類は `sealed interface` + `data object` で書く | レビュー |
| `state-as-sealed-interface` | null と `Boolean` の組み合わせで状態を表さず、`sealed interface` にする | script (候補) |
| `duration-literal` | 時間は Duration リテラル (`2.seconds`) で書く | script |
| `let-null-check` | null チェックは基本 `if` で書き、`?.let { } ?: run { }` を使わない | script (候補) |
| `take-if-only-for-null` | `takeIf` は `if (cond) x else null` の代わりにだけ使う | script (候補) |

### 条件と分岐

| ルール ID | 内容 | 検出 |
|---|---|---|
| `and-only-condition` | 複合条件は `&&` で書ける形にする | script (候補) |
| `less-than-only` | 比較演算子は `<` と `<=` だけを使い、数直線の順に並べる | script |
| `positive-condition` | 否定形の条件 (`!x`) を避け、肯定形で書く | script |
| `no-else-on-sealed-when` | sealed / enum の `when` に `else` を書かない | script (候補) |
| `when-for-closed-types` | enum / sealed の分岐は `if` ではなく `when` で書く | script (候補) |
| `prefer-function-over-sealed-dispatch` | sealed + `when` の網羅性を活かさないなら関数にする | script (候補) |
| `early-return` | `?: return` / `?: throw` で早く抜ける | レビュー |
| `no-deep-if-nesting` | 1 つの関数の中で `if` を 3 段以上ネストさせない | script |
| `prefer-in-set-of` | 同じ値を `==` で複数の候補と比べて `\|\|` でつながず、`in setOf(...)` で書く | script |

### 例外とエラー

| ルール ID | 内容 | 検出 |
|---|---|---|
| `no-std-precondition` | 標準の `check` / `require` / `error` を使わない。スコープ内で自前定義した `require` は可 | script |
| `dedicated-exception` | ライブラリの例外は専用クラスにし、message を引数にしない | レビュー (ライブラリ) |
| `runcatching-rethrow-fatal` | `runCatching` は致命的な例外を投げ直す | レビュー |
| `no-crashing-collection-api` | `first()` などクラッシュしうる API を避け、`find { }?.let { }` を使う | script |
| `invoke-on-completion-callbacks` | `invokeOnCompletion { }` の中で成功・失敗を分岐せず、`onSuccess` / `onCancel` / `onFailure` を名前付き引数で渡す | script |

### 関数と API の形

| ルール ID | 内容 | 検出 |
|---|---|---|
| `named-arguments` | 名前付き引数を基本にする。迷ったら付ける | レビュー |
| `expression-body` | 1 式で書ける関数は式本体にする | レビュー |
| `extract-private-functions` | 長い処理は `private fun` に切り出す。`onCreate` は `setupXxx()` に分ける | script (候補) |
| `top-level-and-extension-functions` | 処理はトップレベル関数・拡張関数で書く | レビュー |
| `prefer-function-reference` | 値を渡すだけのラムダは関数参照 (`map(::toEntity)`) にする | script |
| `operator-plus-minus` | plus / minus にできる拡張は `operator fun` にする | レビュー |
| `no-explicit-invoke` | UseCase は `.invoke()` を付けずに `useCase(arg = x)` と呼ぶ | script (候補) |
| `usecase-fun-interface` | 1 メソッドの UseCase は `fun interface`、Mock は SAM で書く | script (候補) |
| `no-callback-default` | コールバックにデフォルト値を付けない。何もしないときは呼び出し側で明示する | script |
| `minimal-visibility` | 可視性は本当に必要な分だけに絞る。特に constructor を疑う | script (候補) |
| `context-parameters` | 引き回す依存は context parameters で渡す | レビュー |

### コメントと KDoc

| ルール ID | 内容 | 検出 |
|---|---|---|
| `comment-why-only` | コメントには「なぜそうしたか」を書く (回避策・早期 return・普通と違う API・初期化順・何もしない分岐) | レビュー |
| `kdoc-writing` | KDoc はメソッドごとに書く。すぐ嘘になる説明を避け、リネームで直し、図は `txt` ブロックに書く | レビュー |
| `kdoc-public` | public な宣言に KDoc と `## Example` を書く | レビュー (ライブラリ) |
| `empty-lambda-reason` | 空のラムダには何もしない理由をコメントで書く (`no-op` だけは不可) | script |
| `ja-ascii-space` | コメントと文字列で、日本語と英数字の間に半角スペースを入れる | script |

### 書式とファイル

| ルール ID | 内容 | 検出 |
|---|---|---|
| `one-argument-per-line` | 引数・パラメータが 2 つ以上なら 1 行に 1 つずつ書く | script |
| `no-star-import` | star import を使わない | script |
| `final-newline` | ファイルの最終行は必ず改行で終える | script |
| `file-long` / `file-too-long` | 300 行で分割を検討、500 行で分割 | script |
| `no-newline-concat` | 複数行の文字列は `trimIndent()` か `buildString` で書く | script |

### プロジェクトと保守

| ルール ID | 内容 | 検出 |
|---|---|---|
| `all-warnings-as-errors` | ビルド設定で `allWarningsAsErrors = true` を強く推奨する | script |
| `android-config-object` | `minSdk`・`targetSdk` など数年で変わりうる設定は `AndroidConfig` のような object に切り出す | script |
| `ktlint-editorconfig` | 書式は ktlint と `.editorconfig` に任せ、足りない設定を提案する | レビュー |
| `no-println` | `println` を残さず、アプリ用の logger interface でログする | script |
| `unused-after-change` | 呼び出しや参照を消した・変えたら、それで未使用になった宣言が無いかを確かめる (`--diff` のとき) | script (候補) |

### Compose の UI

| ルール ID | 内容 | 検出 |
|---|---|---|
| `launched-effect-without-suspend` | suspend しないなら `LaunchedEffect` を使わない | script (候補) |
| `common-composable-params` | 共通 Composable に使われない引数を出さず、レイアウトだけを共通化する | レビュー |
| `preview-root` | Preview は `= PreviewRoot { }` で包み、中でテーマをもう一度包まない。値は `stringParameter` などで interactive preview から変えられるようにする | script・レビュー |
| `named-preview-parameter-provider` | `PreviewParameterProvider` は直接実装せず、`NamedPreviewParameterProvider` / `NamedCollectionPreviewParameterProvider` を継承する | script (候補) |
| `theme-semantic-grouping` | Theme は定数の寄せ集めにせず、設計上意味のあるまとまりでまとめる | レビュー |

### テスト

| ルール ID | 内容 | 検出 |
|---|---|---|
| `kotest-free-spec` | テストは kotest の FreeSpec。テスト名は日本語で何を保証するか | レビュー |

「script (候補)」は、型や呼び先を見ないと決まらないものである。script は候補として出し、AI が確かめてから指摘にする。
たとえば `else` は、`when` の主語が sealed 型や enum のときだけ違反になる。

## setup レポート

プロジェクトに入れておきたいもののうち、足りないものを HTML の一覧にする。
一覧で入れたいものを選んで「プロンプトをコピー」を押すと、AI にそのまま渡せる依頼文ができる。

```text
このプロジェクトの setup レポートを出して
```

1. `scripts/setup_report.py report` がプロジェクトを調べ、HTML のレポートを書く
2. レポートで、項目ごとに「入れる」「あとで」「要らない」を選び、プロンプトをコピーする
3. コピーしたプロンプトを AI に渡すと、選んだものが入る。「要らない」にした項目は、次から足りないものに数えない

| 項目 | 足りないと判断する条件 |
|---|---|
| `preview-root` | `PreviewRoot` 一式が無い。使っている引数の型に対して tier が足りない。同梱の一式と中身が違う |
| `all-warnings-as-errors` | どの build ファイルにも `allWarningsAsErrors = true` が無い |
| `ktlint-editorconfig` | `.editorconfig` に Kotlin 向けの設定が無い |
| `android-config-object` | build ファイルに SDK・JVM の版が直接書かれている |
| `kotest` | build ファイルと version catalog に kotest の依存が無い |

レビューのときにも知らせる。まだレポートを出していないプロジェクトに足りないものがあれば、レビューの報告の最後に 1 文で伝える。
skill が更新されて項目や同梱の一式が変わったときも、もう一度伝える。

レポートを出した skill の版と「要らない」にした項目は、プロジェクトの `.claude/kotlin-style-setup.json` に残る。

## `PreviewRoot`

Compose の Preview を、interactive preview の画面から操作できるようにする部品一式である。
Preview を `= PreviewRoot { }` で包み、引数を `stringParameter` などで渡すと、Preview の下に操作パネルが出る。
パネルで値を変えると、その場で Composable が描き直される。静的な Preview は `default` の値で描かれる。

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

| やりたいこと | 書き方 |
|---|---|
| 値を変える | `stringParameter(default = ...)`・`intParameter(default = 3, range = 0..5)` など |
| 崩れやすい値をすぐ試す | `hints = listOf("名前" to 値)` |
| null を取りうる引数に渡す | `stringParameter.nullable(...)` |
| 値と `onValueChange` の組に渡す | `stringParameter.state(...)` |
| 見せ方を選ぶ | 数値は `.slider` / `.field` / `.stepper`、候補は `.row` / `.dropdown` / `.radio` |
| コールバックが呼ばれたことを見る | `event(name = "onClick")`。引数があるものは `valueEvent(...)`・`valueEvent2(...)`・`valueEvent3(...)` |
| 呼ばれたときに Preview の状態も変える | `event(name = "onDismiss") { visible = false }` |
| 種別が無い型に渡す | `choiceParameter(default = ..., hints = ...)`・`enumParameter(default = ...)` |

density・fontScale・RTL・背景色・文字色などは、何も書かなくてもパネルの Environment から切り替えられる。Android ではダークテーマも切り替えられる。

`@PreviewParameter` に渡す provider も一緒に入る。

| やりたいこと | 書き方 |
|---|---|
| 値に名前を付けて並べる | `NamedPreviewParameterProvider` を継承し、`"名前" to 値` を並べる |
| enum の `entries` や List をそのまま並べる | `NamedCollectionPreviewParameterProvider` を継承し、`collection` を渡す |
| いくつかの provider を 1 つにまとめる | builder の中で `addAll(provider = ...)` |
| 2 つ (3 つ) の provider の全部の組み合わせを作る | builder の中で `addCombinations(first = ..., second = ...) { a, b -> ... }` |

### 入れ方

```text
このプロジェクトに PreviewRoot を入れて
```

`xxxParameter` (種別) は tier に分かれている。
`scripts/preview_root.py scan` がプロジェクトの Composable の引数の型を数え、使われている型がある tier までを勧める。

| tier | 渡せる型 |
|---|---|
| 0 (必ず入る) | `PreviewRoot` 本体、コールバック (`event` / `valueEvent`)、`choiceParameter`、Environment、`NamedPreviewParameterProvider` とその仲間 |
| 1 | String・Boolean・Int・Long・Float・Double・enum・List |
| 2 | Dp・TextUnit・Color・slot (`@Composable () -> Unit`)・Shape・TextStyle・PaddingValues・Modifier |
| 3 | Alignment・Arrangement・TextAlign・FontWeight・ContentScale・Painter・Duration・DpSize |

`scripts/preview_root.py install` が、package の宣言とプロジェクトのテーマの呼び出しを差し込んでファイルを置く。
パネルは、Material 2 と Material 3 のうちプロジェクトが使っている方で作る。

- tier を上げてもう一度実行すると、足りない種別だけが足される
- プロジェクトで編集したファイルは上書きしない
- プロジェクト独自の型の種別や、プロジェクトの CompositionLocal の切り替えも足せる

同梱の一式は、CI が Compose Multiplatform (desktop) と Android (Robolectric) の両方で UI テストを回して確かめている。

## コンテキストを節約する仕組み

レビューする AI は、ルールを全部は読まない。script が対象のコードを見て、効くルールだけを選んで本文を出す。

| ルールの `detect` | AI に渡すもの |
|---|---|
| `script` (違反が機械で決まる) | 本文は渡さない。script の指摘メッセージだけで足りる |
| `candidate` (候補を確かめる) | 候補が出たときだけ、確かめ方を書いた本文を渡す |
| `review` (AI が読んで判断する) | タグが対象のコードに合うときだけ本文を渡す |

タグは次の 4 つで、script が対象のコードから判定する。

- `general`: いつも付く
- `compose`: Compose の import か `@Composable` がある
- `test`: テストのディレクトリにある、または kotest / JUnit を import している
- `library`: 近くの build ファイルが `explicitApi()` を有効にしている (`--library` でも付く)

違反の検出と、選んだルールの本文は 1 回の実行 (`--show-rules`) でまとめて出る。
たとえば評価用の Compose 画面 (2 ファイル) では、60 ルールのうち 23 ルールの本文だけが渡る。

## 同梱ファイル

| ファイル | 役割 |
|---|---|
| [`SKILL.md`](./kotlin-style/SKILL.md) | レビューの手順と、setup への入口 |
| `references/rules/<ルール ID>.md` | ルール 1 つ。frontmatter にタグ・分類・検出方法・要約を持つ |
| [`scripts/check_style.py`](./kotlin-style/scripts/check_style.py) | 違反と候補を検出し、読むべきルールを選ぶ (`--show-rules`・`--json`・`--diff BASE`・`--list-rules`) |
| [`scripts/test_check_style.py`](./kotlin-style/scripts/test_check_style.py) | script のテスト (`python3 -m unittest`) |
| [`references/setup/report.md`](./kotlin-style/references/setup/report.md) | setup レポートを作り、選ばれたものを入れる手順 |
| `references/setup/<項目>.md` | 項目ごとの入れ方 |
| [`scripts/setup_report.py`](./kotlin-style/scripts/setup_report.py) | 足りないものを調べてレポートを書く (`report`)。ほかに `dismiss`・`restore`・`apply`・`notice` がある |
| [`scripts/test_setup_report.py`](./kotlin-style/scripts/test_setup_report.py) | 上の script のテスト |
| [`assets/setup/items.json`](./kotlin-style/assets/setup/items.json) | レポートに出す項目の一覧 |
| [`assets/setup/report.html`](./kotlin-style/assets/setup/report.html) | レポートの HTML のひな形 |
| [`references/preview-root/setup.md`](./kotlin-style/references/preview-root/setup.md) | `PreviewRoot` をプロジェクトに入れる手順 |
| [`references/preview-root/add-parameter.md`](./kotlin-style/references/preview-root/add-parameter.md) | 種別と Environment の足し方 |
| [`references/preview-root/generate-proposal.md`](./kotlin-style/references/preview-root/generate-proposal.md) | 同じ形の Preview を自動生成する案 |
| [`scripts/preview_root.py`](./kotlin-style/scripts/preview_root.py) | 入れる tier を勧め (`scan`)、一式をプロジェクトに置く (`install`) |
| [`scripts/test_preview_root.py`](./kotlin-style/scripts/test_preview_root.py) | 上の script のテスト |
| [`assets/preview-root/manifest.json`](./kotlin-style/assets/preview-root/manifest.json) | tier と種別、種別が受け持つ型の一覧 |
| [`assets/preview-root/kotlin/`](./kotlin-style/assets/preview-root/kotlin/) | `PreviewRoot` 一式の Kotlin ファイル。本体・tier ごとの種別・Material 2 / 3 用・Android 用に分かれている |

## 既知の制約

- script は正規表現で読むので、型は分からない。型が要るルールは候補として出し、AI が確かめる
- `launched-effect-without-suspend` は、既知の suspend 関数の名前で判断する。プロジェクト独自の suspend 関数だけを呼ぶ `LaunchedEffect` も候補に出る
- プロジェクトの CLAUDE.md や `.claude/rules/` と食い違うときは、プロジェクトの規約を優先する
- `preview_root.py scan` も正規表現で引数の型を読む。typealias や別名 import の型は「種別が無い型」に数える
- `PreviewRoot` のダークテーマの切り替えは Android だけにある。ほかの環境では、テーマが読むシステムの設定を差し替える公開 API が無い
