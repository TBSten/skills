# Preview の自動生成の提案

同じ形の Preview (Composable を呼んで、引数ごとに `xxxParameter` を並べるだけ) がいくつも並んでいるプロジェクトで、KSP などによる自動生成を提案するときの形。提案に留め、プロセッサは勝手に作らない。

## 提案する形

- Composable に `@GeneratePreviewTemplate` を付けると、次の 3 つが生成される
  - `XxxPreviewTemplate`: 引数ごとに、型に合う `xxxParameter` を既定で並べた Preview 本体。中で `PreviewRoot` を使う
  - `XxxPreviewParameter`: Composable の引数をまとめた型
  - `XxxPreviewParameterProvider`: `XxxPreviewParameter` の `NamedPreviewParameterProvider`
- Preview 側は `@PreviewParameter(XxxPreviewParameterProvider::class)` で受け取り、`= XxxPreviewTemplate(parameter = parameter, ...)` と書く。変えたい引数だけを `PreviewRootScope` のラムダで上書きする
- 生成するものは注釈の引数でカスタムできるようにする。関数名 (`previewTemplateFunName`)、Parameter・Provider の名前、生成するかどうかを同じように指定できるようにする
- 引数の型と種別の対応は、プロジェクトに入っている `xxxParameter` (tier と、足した種別) に合わせる。種別が無い型は、上書きのラムダを必須にする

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

## レビューとの関係

`= XxxPreviewTemplate(` で始まる Preview は、`preview-root` の script の検査を通る (`PreviewRoot` を中で使うため)。
