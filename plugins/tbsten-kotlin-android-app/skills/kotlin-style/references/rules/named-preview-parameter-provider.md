---
id: named-preview-parameter-provider
tags: [compose]
category: compose
detect: candidate
summary: PreviewParameterProvider は直接実装せず、NamedPreviewParameterProvider / NamedCollectionPreviewParameterProvider を継承する。provider をまとめるときは addAll / addCombinations
---

# named-preview-parameter-provider

- `PreviewParameterProvider` / `CollectionPreviewParameterProvider` を直接実装しない。`values` と `getDisplayName` を毎回書くボイラープレートになり、Preview の一覧に `Foo 0` `Foo 1` のような名前しか出ない
- 値に名前を付けて並べるなら `NamedPreviewParameterProvider` を継承し、`"名前" to 値` を並べる。数が多い・ループで作るなら builder の constructor を使う
- enum の `entries`・List・Set など、すでにある `Iterable` の要素をそのまま並べるなら `NamedCollectionPreviewParameterProvider` を継承し、`collection` を渡す。名前は enum なら `name`、それ以外は `toString()` になる。変えるなら `name = { ... }`
- いくつかの provider を 1 つにまとめるなら、builder の中で `addAll(provider = ...)` を呼ぶ。名前は元の provider のものを引き継ぐ
- 1 つの Preview が取れる `@PreviewParameter` は 1 つ。2 つ (3 つ) の provider の全部の組み合わせが欲しいときは、builder の中で `addCombinations(first = ..., second = ...) { a, b -> ... }` を呼ぶ。名前は `Small × 有効` のようにつながる
- 名前の先頭には既定で 0 埋めの連番 (`01: `) が付き、Preview の一覧が並べた順に並ぶ。要らなければ `keepOrder = false`
- これらは `PreviewRoot` (`preview-root`) と一緒に入る。無いプロジェクトでは、この skill の `references/preview-root/setup.md` に従って入れるよう提案する
- `"名前" to 値` の `Pair` は、このための例外として `no-pair-triple` の対象外。script も `PreviewParameterProvider` を含むファイルでは `Pair` を拾わない
- script は `abstract` でないクラス・object が `PreviewParameterProvider<` / `CollectionPreviewParameterProvider<` を直接継承しているところを候補にする。候補を確定するときは、値を遅延で作る必要がある (重い・無限の Sequence) など、`NamedPreviewParameterProvider` では書けない理由が無いことを確かめる

```kotlin
// NG
class CardStateProvider : PreviewParameterProvider<CardState> {
    override val values = sequenceOf(
        CardState(title = "りんご", soldOut = false),
        CardState(title = "みかん", soldOut = true),
    )
}

class ThemeModeProvider : CollectionPreviewParameterProvider<ThemeMode>(ThemeMode.entries)

// OK
class CardStateProvider : NamedPreviewParameterProvider<CardState>(
    "通常" to CardState(
        title = "りんご",
        soldOut = false,
    ),
    "売り切れ" to CardState(
        title = "みかん",
        soldOut = true,
    ),
)

class CardStateManyProvider : NamedPreviewParameterProvider<CardState>(
    builder = {
        repeat(10) { i ->
            add(
                "$i 件目" to CardState(
                    title = "商品 $i",
                    soldOut = i % 2 == 0,
                ),
            )
        }
    },
)

class ThemeModeProvider : NamedCollectionPreviewParameterProvider<ThemeMode>(collection = ThemeMode.entries)

class PriceProvider : NamedCollectionPreviewParameterProvider<Int>(
    collection = setOf(0, 980, 1_000_000),
    name = { "$it 円" },
)

class AllCardStateProvider : NamedPreviewParameterProvider<CardState>(
    builder = {
        addAll(provider = CardStateProvider())
        add(
            "長いタイトル" to CardState(
                title = "あ".repeat(n = 40),
                soldOut = false,
            ),
        )
    },
)

class ButtonStateProvider : NamedPreviewParameterProvider<ButtonState>(
    builder = {
        addCombinations(
            first = ButtonSizeProvider(),
            second = EnabledProvider(),
        ) { size, enabled ->
            ButtonState(
                size = size,
                enabled = enabled,
            )
        }
    },
)
```
