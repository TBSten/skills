package me.tbsten.previewrootcheck.preview

import androidx.compose.ui.tooling.preview.PreviewParameterProvider
import kotlin.test.Test
import kotlin.test.assertEquals

// The snippets of references/rules/named-preview-parameter-provider.md, compiled and run.

enum class ThemeMode { Light, Dark }

enum class ButtonSize { Small, Large }

data class ButtonState(
    val size: ButtonSize,
    val enabled: Boolean,
)

data class CardState(
    val title: String,
    val soldOut: Boolean,
)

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

class ThemeModeProvider : NamedCollectionPreviewParameterProvider<ThemeMode>(collection = ThemeMode.entries)

class PriceProvider : NamedCollectionPreviewParameterProvider<Int>(
    collection = setOf(0, 980, 1_000_000),
    name = { "$it 円" },
)

class UnorderedPriceProvider : NamedCollectionPreviewParameterProvider<Int>(
    collection = (1..3).asIterable(),
    keepOrder = false,
)

class ButtonSizeProvider : NamedCollectionPreviewParameterProvider<ButtonSize>(collection = ButtonSize.entries)

class EnabledProvider : NamedPreviewParameterProvider<Boolean>(
    "有効" to true,
    "無効" to false,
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

/** A provider written without the kit: it has no names of its own. */
class PlainCountProvider : PreviewParameterProvider<Int> {
    override val values: Sequence<Int> = sequenceOf(1, 2)
}

class ThreeWayProvider : NamedPreviewParameterProvider<String>(
    builder = {
        addCombinations(
            first = ThemeModeProvider(),
            second = PlainCountProvider(),
            third = EnabledProvider(),
        ) { mode, count, enabled ->
            "$mode/$count/$enabled"
        }
    },
)

class PreviewParameterProvidersTest {
    private fun <T> PreviewParameterProvider<T>.displayNames(): List<String?> =
        List(size = values.count()) { index -> getDisplayName(index = index) }

    @Test
    fun namesAreNumberedInTheOrderTheyWereWritten() {
        val provider = CardStateProvider()
        assertEquals(
            expected = listOf("1: 通常", "2: 売り切れ"),
            actual = provider.displayNames(),
        )
        assertEquals(
            expected = listOf("りんご", "みかん"),
            actual = provider.values.map { it.title }.toList(),
        )
    }

    @Test
    fun aCollectionOfEnumEntriesIsNamedByTheEntryName() {
        val provider = ThemeModeProvider()
        assertEquals(
            expected = listOf("1: Light", "2: Dark"),
            actual = provider.displayNames(),
        )
        assertEquals(
            expected = ThemeMode.entries.toList(),
            actual = provider.values.toList(),
        )
    }

    @Test
    fun anyIterableCanBeGivenWithItsOwnNames() {
        assertEquals(
            expected = listOf("1: 0 円", "2: 980 円", "3: 1000000 円"),
            actual = PriceProvider().displayNames(),
        )
        assertEquals(
            expected = listOf("1", "2", "3"),
            actual = UnorderedPriceProvider().displayNames(),
        )
    }

    @Test
    fun combinationsHoldEveryPairOfTheTwoProviders() {
        val provider = ButtonStateProvider()
        assertEquals(
            expected = listOf("1: Small × 有効", "2: Small × 無効", "3: Large × 有効", "4: Large × 無効"),
            actual = provider.displayNames(),
        )
        assertEquals(
            expected = ButtonState(
                size = ButtonSize.Large,
                enabled = false,
            ),
            actual = provider.values.last(),
        )
    }

    @Test
    fun providersCanBePutIntoOneWithExtraValues() {
        val provider = AllCardStateProvider()
        assertEquals(
            expected = listOf("1: 通常", "2: 売り切れ", "3: 長いタイトル"),
            actual = provider.displayNames(),
        )
    }

    @Test
    fun threeProvidersAndAProviderWithoutNamesCombineToo() {
        val provider = ThreeWayProvider()
        assertEquals(
            expected = 8,
            actual = provider.values.count(),
        )
        assertEquals(
            expected = "1: Light × 1 × 有効",
            actual = provider.getDisplayName(index = 0),
        )
        assertEquals(
            expected = "Dark/2/false",
            actual = provider.values.last(),
        )
    }
}
