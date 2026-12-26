---
id: preview-root
aliases: [preview-scope]
tags: [compose]
category: compose
detect: review
summary: Preview は = PreviewRoot { } で包み、中でテーマを包まない。引数は stringParameter などで interactive preview から変えられるようにする
---

# preview-root

- Preview 関数は式本体で `= PreviewRoot { ... }` と書く。テーマ・Preview 用のダミーの依存・interactive preview 用の操作パネルなど、Preview だけのテコ入れを `PreviewRoot` の 1 箇所に集める
- `PreviewRoot` の中で `AppTheme { }` などのテーマをもう一度包まない。テーマは `PreviewRoot` が当てる
- 引数は固定値でなく、型に合う `xxxParameter` で渡す。interactive preview のパネルから変えられ、静的な Preview は `default` で描かれる
  - `stringParameter(default = "Click me")`・`booleanParameter(name = "enabled")`・`intParameter(default = 3, range = 0..5)` など。プロジェクトにある種別は `PreviewRootScope` の拡張 (`XxxParameter.kt`) を見る
  - 崩れやすい値は `hints = listOf("名前" to 値)` に並べる
  - null を取りうる引数は `stringParameter.nullable(...)`、値と `onValueChange` の組は `stringParameter.state(...)`
  - 見せ方は factory で選ぶ。数値は `.slider` / `.field` / `.stepper`、候補は `.row` / `.dropdown` / `.radio`
  - 合う種別が無い型は `choiceParameter(default = ..., hints = ...)`。enum は `enumParameter(default = ...)`
- コールバックは `event(name = "onClick")`。引数を受け取るものは、引数の数に合わせて `valueEvent(name = "onItemClick")`・`valueEvent2(name = "onMove")`・`valueEvent3(name = "onResize")`。引数の型は渡す先から決まる。呼ばれたことが引数と一緒にパネルに出る。`{}` を渡さない
  - 呼ばれたときに Preview の中の状態も変えたいなら、末尾にラムダを渡す。`event(name = "onDismiss") { visible = false }`・`valueEvent(name = "onQueryChange") { query = it }`・`valueEvent2(name = "onMove") { from, to -> ... }`
  - 値を返す・引数が 4 つ以上など、どれにも合わない形は `{ item -> logEvent(event = "onLongClick($item)"); true }`
- density・fontScale・RTL・ダークテーマ・背景色などは `PreviewRoot` がパネルの Environment に出す。Preview の中で `CompositionLocalProvider` を書いて切り替えない
- 値の組み合わせを一覧で並べたいなら `@PreviewParameter` と `NamedPreviewParameterProvider` を使う (`named-preview-parameter-provider`)。1 つの Preview の中で触って確かめたい値は `xxxParameter` にする
- 足りないものは提案に留め、ユーザーが求めたら次のファイルを読んで進める
  - `PreviewRoot` が無い・種別の tier が足りない: この skill の `references/preview-root/setup.md`
  - 何度も出てくる型に種別が無い・プロジェクトの CompositionLocal を Environment に出したい: `references/preview-root/add-parameter.md`
  - 同じ形の Preview がいくつも並んでいる: `references/preview-root/generate-proposal.md`
- Preview の包み方は script が error で出す。Preview の中で Composable に固定値 (文字列・`true`・数値・`Enum.Entry`) を渡している所は、script が候補 (check) で出す。触って変えたくなる値なら違反として、型に合う `xxxParameter` を直し方に書く。`event` やテーマの二重包みなど、それ以外は読んで確かめる。script は Preview の本体が `= PreviewRoot {` か `= XxxPreviewTemplate(` で始まるかを見る。見る注釈は `@Preview` と androidx の multipreview (`@PreviewLightDark` / `@PreviewScreenSizes` / `@PreviewFontScale` / `@PreviewDynamicColors`)。プロジェクト独自の multipreview 注釈を付けた関数はレビューで見る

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
            hints = listOf("Emoji" to "🎉🎉🎉"),
        ),
        enabled = booleanParameter(name = "enabled"),
        badge = stringParameter.nullable(name = "badge"),
        onClick = event(name = "onClick"),
    )
}
```
