# てべすてん流 Kotlin スタイル

レビューの基準。各ルールの見出しは ID で、指摘にはこの ID を付ける。

- **対象**: `全体` は Kotlin のコードすべて (アプリ・ライブラリ・テスト)。`ライブラリ` は Maven 等に公開するライブラリのコードだけ
- **検出**: `script` は `check_style.py` が severity `error` で出す (そのまま違反)。`script (候補)` は severity `check` で出す候補で、レビューする側が型や呼び先を確かめて確定する。`レビュー` は script では見ないので、コードを読んで判断する

## 書式

### ktlint-editorconfig
- 対象: 全体 / 検出: レビュー (ktlint)
- 書式は ktlint と `.editorconfig` に任せ、手で揃えない。末尾カンマは宣言側・呼び出し側の両方で付ける
- プロジェクトに ktlint が入っていれば、その結果を優先する。手で書式を指摘しない

### final-newline
- 対象: 全体 / 検出: script
- ファイルの最終行は必ず改行で終える。`.editorconfig` に `insert_final_newline = true` が無ければ、レビューの最後にそれを提案する

### no-star-import
- 対象: 全体 / 検出: script
- `import foo.*` を使わない。名前ごとに import する

### file-long / file-too-long
- 対象: 全体 / 検出: script
- 1 ファイルは 10〜300 行を目安にする。300 行を超えたら分割を検討 (`file-long`)、500 行を超えたら責務で分割する (`file-too-long`)

## 型

### no-unsafe-cast
- 対象: 全体 / 検出: script
- `as` を使わない。`as? T ?: throw <専用の例外>` にする。素の `ClassCastException` では何が起きたかが伝わらない

```kotlin
// NG
val scope = this as ModuleAwareLayoutScope
// OK
val scope = this as? ModuleAwareLayoutScope
    ?: throw UnsupportedLayoutScopeException(actualType = this::class.simpleName ?: "unknown")
```

### no-not-null-assertion
- 対象: 全体 / 検出: script
- `!!` を使わない。null にならない理由があるなら型で表す。無いなら `?: return` / `?: throw <専用の例外>` で扱う

### no-else-on-sealed-when
- 対象: 全体 / 検出: script (候補)
- sealed 型・enum を主語にした `when` に `else` を書かない。全部の分岐を列挙し、分岐が増えたときにコンパイルエラーで気づけるようにする。文法的には通るが、保守性のためにやめる
- 候補を確定するときは主語の型を確かめる。主語が `Int` や `String` など閉じていない型なら `else` は必要なので指摘しない

### prefer-function-over-sealed-dispatch
- 対象: 全体 / 検出: レビュー
- sealed + `when` の網羅性を活かさないなら、sealed 型を作らずに関数にする。型を作ってそれを 1 箇所の `when` で振り分けるだけなら、関数を直接呼ぶ方が読みやすい

```kotlin
// NG: UiAction を作って dispatch し、受け手の when で振り分けるだけ
dispatch(UiAction.OnItemClick(itemId))

// OK
dispatch.onItemClick(itemId = itemId)
```

- sealed を残してよいのは、分岐の網羅を複数箇所で使う・値として保存や比較をする・列挙そのものに意味がある場合

### prefer-sealed-interface
- 対象: 全体 / 検出: レビュー
- 閉じた分類は `sealed interface` で書き、状態を持たない要素は `data object` にする。共通の状態を持たせたいときだけ `sealed class`

## 関数

### named-arguments
- 対象: 全体 / 検出: レビュー
- 呼び出しでは名前付き引数を基本にする。位置引数は何を渡しているかが分かりにくい。迷ったら付ける
- 付けなくてよいもの: Java のメソッド呼び出し (名前付き引数が使えない)、引数が 1 つで関数名から意味が明らか (`listOf(a, b)`・`println(x)`・`require` 系の自前関数など)、末尾のラムダ
- 指摘は「意味が読み取れない位置引数」(`true` / `null` / 数値リテラル、同じ型が並ぶ引数) を優先する

```kotlin
// NG
Item(id, name, true, null)
// OK
Item(id = id, name = name, isPinned = true, parent = null)
```

### expression-body
- 対象: 全体 / 検出: レビュー
- 1 つの式で書ける関数は式本体 (`= ...`) にする

### top-level-and-extension-functions
- 対象: 全体 / 検出: レビュー
- 状態を持たない処理はトップレベル関数・拡張関数で書き、`object` や Util クラスに閉じ込めない

### early-return
- 対象: 全体 / 検出: レビュー
- 前提を満たさないときは `?: return` / `?: throw` で早く抜け、ネストを深くしない

### context-parameters
- 対象: 全体 / 検出: レビュー
- 何層も引き回す依存 (logger・options など) は context parameters で渡し、各層は必要な能力だけを宣言する。呼び出しごとに変わる値は普通の引数にする

## 文字列

### no-newline-concat
- 対象: 全体 / 検出: script
- 複数行の文字列は `"""...""".trimIndent()` で書き、組み立ては `buildString` / `buildList` を使う。`"...\n" + "..."` の連結は使わない

## エラー

### no-std-precondition
- 対象: 全体 / 検出: script
- 標準の `check` / `require` / `error` / `checkNotNull` / `requireNotNull` を使わない。条件を満たさなかったときの挙動 (何を投げるか・どんな文面か) を標準ライブラリに決めさせない。専用の例外を投げるか、早く return する
- プロジェクトがスコープ内で自前定義した `require` (例: `ActionScope` の中の `require`) は使ってよい。script はこれを見分けられないので、呼び先を確かめて自前定義なら指摘から外す

### dedicated-exception
- 対象: ライブラリ / 検出: レビュー
- ライブラリが投げる例外は専用のクラスにし、名前は `<ライブラリ名><何が起きたか>Exception` にする。スタックトレースに一般名しか出ないと、利用者は自分とライブラリのどちらが悪いかを切り分けられない
- `message` を引数に取らない。値をプロパティで受け取り、文面は例外クラスの中で組む
- 文面は英語・ASCII のみで、「何が起きたか → なぜだめか → どう直すか」の順に書く。ライブラリ自身の前提が崩れた (バグ) ときは、ライブラリのバグであることと報告先を書く

### runcatching-rethrow-fatal
- 対象: 全体 / 検出: レビュー
- `runCatching` は `Throwable` を全部飲む。握るなら致命的なもの (`VirtualMachineError`・`LinkageError`・`InterruptedException`・`CancellationException`) を投げ直す

## コメント

### comment-why-only
- 対象: 全体 / 検出: レビュー
- コメントは英語で書く
- コードで表せず、書いていないと誤った編集を招く制約 (API の癖・必須の順序・一見不要に見える依存) だけを 1 行で書く。次の行が何をするか・名前から分かる役割は書かない

### kdoc-public
- 対象: ライブラリ / 検出: レビュー
- public 宣言には KDoc を書く。順序は 1 行要約 → 詳細 → `## Example` → `@param` 等のタグ。型とトップレベル関数には `## Example` を 1 つ以上付ける。`override` には不要

## 可視性

### minimal-visibility
- 対象: 全体 / 検出: レビュー
- 宣言ごとに必要最小の可視性を選ぶ (`private` → `internal` → 公開)
- ライブラリでは `explicitApi()` を有効にして `public` を省略しない。他モジュール専用の公開宣言には `@Internal<Lib>Api`、形が固まっていない公開 API には `@Experimental<Lib>Api` を付ける

## 命名

### const-pascal-case
- 対象: 全体 / 検出: script
- `const val` は PascalCase で書く (`MaxRetryCount`)。SCREAMING_SNAKE_CASE (`MAX_RETRY_COUNT`) にしない
- lint もこれに合わせる。ktlint を使うプロジェクトでは `.editorconfig` に `ktlint_property_naming_constant_naming = pascal_case` を入れる。入っていなければ、レビューの最後にそれを提案する

## Compose

### composable-pascal-case
- 対象: 全体 / 検出: レビュー (ktlint)
- `@Composable` で UI を出す関数は PascalCase にする

### launched-effect-without-suspend
- 対象: 全体 / 検出: script (候補)
- `LaunchedEffect` の中で suspend しないなら `LaunchedEffect` を使わない。Composition 後に一度走らせたいだけなら `SideEffect`、後片付けが要るなら `DisposableEffect`、イベントで走らせるならイベントのコールバックで呼ぶ
- script は既知の suspend 呼び出しが 1 つも無いものを候補にする。候補を確定するときは、中の呼び出しが suspend 関数でないことを確かめる

## テスト

### kotest-free-spec
- 対象: 全体 / 検出: レビュー
- テストは kotest の `FreeSpec` で書き、アサーションは kotest の matcher を使う。合理的な理由 (既存プロジェクトが別の仕組みで統一されている等) が無い限り逸れない
- テスト名は日本語で「何を保証するか」を書く (「〇〇のとき △△ になる」)。手順ではなく振る舞いを書く
- テスト名・関数名・ファイル名に連番 (`01`・`case1`) を付けない
- 新しいテストを足したら、一度わざと実装を壊して落ちることを確かめる
