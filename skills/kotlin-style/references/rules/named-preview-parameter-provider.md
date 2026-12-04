---
id: named-preview-parameter-provider
tags: [compose]
detect: candidate
summary: PreviewParameterProvider は直接実装せず、NamedPreviewParameterProvider / EnumPreviewParameterProvider を継承する
---

# named-preview-parameter-provider

- `PreviewParameterProvider` / `CollectionPreviewParameterProvider` を直接実装しない。`values` と `getDisplayName` を毎回書くボイラープレートになり、Preview の一覧に `Foo 0` `Foo 1` のような名前しか出ない
- 値に名前を付けて並べるなら `NamedPreviewParameterProvider` を継承し、`"名前" to 値` を並べる。数が多い・ループで作るなら builder の constructor を使う
- enum の値を全部 (または一部) 並べるなら `EnumPreviewParameterProvider` を継承し、`entries` を渡す。名前は enum の `name` になる
- 名前の先頭には既定で 0 埋めの連番 (`01: `) が付き、Preview の一覧が並べた順に並ぶ。要らなければ `keepOrder = false`
- この 2 つが無いプロジェクトでは、`${CLAUDE_SKILL_DIR}/assets/preview/NamedPreviewParameterProvider.kt` を `PreviewRoot` (`preview-root`) と同じ UI モジュールにコピーするよう提案する (package を足す)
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

class ThemeModeProvider : EnumPreviewParameterProvider<ThemeMode>(entries = ThemeMode.entries)
```
