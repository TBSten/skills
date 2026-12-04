---
id: preview-root
aliases: [preview-scope]
tags: [compose]
detect: review
summary: Preview は = PreviewRoot { } で包み、中でテーマを包まない。値は stringParameter などで interactive preview から変えられるようにする
---

# preview-root

- Preview 関数は式本体で `= PreviewRoot { ... }` と書く。テーマ・Preview 用のダミーの依存・interactive preview 用の操作パネルなど、Preview だけのテコ入れを `PreviewRoot` の 1 箇所に集める
- `PreviewRoot` の中で `AppTheme { }` などのテーマをもう一度包まない。テーマは `PreviewRoot` が当てる
- `PreviewRoot` のブロックのレシーバ `PreviewRootScope` で、値を interactive preview から変えられるようにする
  - 文字列は `stringParameter(既定値, hints = listOf("名前" to 値, ...))`。空文字・長い文字列など、崩れやすい値を `hints` に並べる
  - Boolean は `booleanParameter("名前")`
  - コールバックは `event("onClick")`、値を受け取るものは `valueEvent<String>("onValueChange")`。呼ばれたことがパネルに出る。`{}` を渡さない
  - 静的な Preview では既定値で描かれる。パネルは Preview の下に畳んで出し、押すと開く
- 値の組み合わせを一覧で並べたいなら `@PreviewParameter` と `NamedPreviewParameterProvider` を使う (`named-preview-parameter-provider`)。1 つの Preview の中で触って確かめたい値は `stringParameter` などにする
- `PreviewRoot` が無いプロジェクトでは、`${CLAUDE_SKILL_DIR}/assets/preview/` の `PreviewRoot.kt`・`PreviewRootScope.kt`・`PreviewControl.kt`・`PreviewControlPanel.kt` をプロジェクトの UI モジュールにコピーするよう提案する。コピーしたら package を足し、`PreviewRoot.kt` の `AppTheme` をプロジェクトのテーマに置き換える。`PreviewScope` など別名のものが既にあれば、`PreviewRoot` に改名して `PreviewRootScope` の機能を足す
- 同じ形の Preview (Composable を呼んで、引数ごとに `stringParameter` を並べるだけ) がいくつも並んでいたら、KSP などで自動生成する案を提案してよい。提案に留め、プロセッサは勝手に作らない。提案する形は次のとおり
  - Composable に `@GeneratePreviewTemplate` を付けると、`XxxPreviewTemplate` (引数ごとに `stringParameter` などを既定で並べた Preview 本体)・`XxxPreviewParameter`・`XxxPreviewParameterProvider` が生成される
  - `XxxPreviewTemplate` は中で `PreviewRoot` を使う。Preview 側は `@PreviewParameter(XxxPreviewParameterProvider::class)` で受け取り、`= XxxPreviewTemplate(parameter = parameter, text = { stringParameter(...) })` のように、必要な引数だけを `PreviewRootScope` のラムダで上書きする
  - 生成するものは注釈の引数でカスタムできるようにする (例: `@GeneratePreviewTemplate(previewTemplateFunName = "MyButtonPreviewWithHoge")` で関数名を変える。Provider・Parameter の名前、生成するかどうかも同じように指定できるようにする)

```kotlin
@GeneratePreviewTemplate(previewTemplateFunName = "MyButtonPreviewTemplate")
@Composable
fun MyButton(
    text: String,
    enabled: Boolean,
    onClick: () -> Unit,
) { /* ... */ }

@Preview
@Composable
private fun MyButtonPreview(
    @PreviewParameter(MyButtonPreviewParameterProvider::class) parameter: MyButtonPreviewParameter,
) = MyButtonPreviewTemplate(
    parameter = parameter,
    text = { stringParameter(default = "Click me") },
)
```

- Preview の包み方は script が error で出す。`event` やテーマの二重包みなど、それ以外は読んで確かめる。script は Preview の本体が `= PreviewRoot {` か `= XxxPreviewTemplate(` で始まるかを見る。見る注釈は `@Preview` と androidx の multipreview (`@PreviewLightDark` / `@PreviewScreenSizes` / `@PreviewFontScale` / `@PreviewDynamicColors`)。プロジェクト独自の multipreview 注釈を付けた関数はレビューで見る

```kotlin
// NG
@Preview
@Composable
private fun MyButtonPreview() {
    AppTheme {
        MyButton(
            text = "Click me",
            enabled = true,
            onClick = {},
        )
    }
}

// OK
@Preview
@Composable
private fun MyButtonPreview() = PreviewRoot {
    MyButton(
        text = stringParameter(
            default = "Click me",
            hints = listOf(
                "Default" to "Click me",
                "Empty" to "",
                "Long" to "abcdefghijklmnopqrstuvwxyz".repeat(10),
            ),
        ),
        enabled = booleanParameter(name = "enabled"),
        onClick = event(name = "onClick"),
    )
}
```
