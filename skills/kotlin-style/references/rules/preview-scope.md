---
id: preview-scope
tags: [compose]
detect: script
summary: Preview は = PreviewScope { } で包み、中で AppTheme { } をもう一度包まない
---

# preview-scope

- Preview 関数は式本体で `= PreviewScope { ... }` と書く。Preview 用のテコ入れ (テーマ・フォント・ダミーの依存・`LocalInspectionMode` まわりなど) をしたくなったとき、`PreviewScope` の 1 箇所を直せば全 Preview に効く
- `PreviewScope` の中で `AppTheme { }` などのテーマをもう一度包まない。テーマは `PreviewScope` が当てる
- `PreviewScope` が無いプロジェクトでは、プロジェクトの UI モジュールに作る (テーマを当てるだけの `@Composable fun PreviewScope(content: @Composable () -> Unit)` から始めてよい)
- script が見る注釈は `@Preview` と androidx の multipreview (`@PreviewLightDark` / `@PreviewScreenSizes` / `@PreviewFontScale` / `@PreviewDynamicColors`)。プロジェクト独自の multipreview 注釈を付けた関数はレビューで見る

```kotlin
// NG
@Preview
@Composable
private fun ProductCardPreview() {
    AppTheme {
        ProductCard(product = SampleProduct)
    }
}

// OK
@Preview
@Composable
private fun ProductCardPreview() = PreviewScope {
    ProductCard(product = SampleProduct)
}
```
