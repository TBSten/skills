import androidx.compose.ui.tooling.preview.PreviewParameterProvider

/**
 * [NamedPreviewParameterProvider] over the elements of any [Iterable].
 * The name of each preview is made from the element: the `name` of an enum entry, `toString()` of anything else.
 *
 * ## Example
 *
 * ```kotlin
 * class ThemeModeProvider : NamedCollectionPreviewParameterProvider<ThemeMode>(collection = ThemeMode.entries)
 *
 * class PriceProvider : NamedCollectionPreviewParameterProvider<Int>(
 *     collection = listOf(0, 980, 1_000_000),
 *     name = { "$it 円" },
 * )
 * ```
 */
abstract class NamedCollectionPreviewParameterProvider<T>(
    collection: Iterable<T>,
    keepOrder: Boolean = true,
    name: (T) -> String = ::defaultPreviewName,
) : NamedPreviewParameterProvider<T>(
    namesAndValues = collection.map { name(it) to it }.toTypedArray(),
    keepOrder = keepOrder,
)

/**
 * The names and values of any provider, to build another provider from them.
 * A [NamedPreviewParameterProvider] gives its names without the leading number.
 */
internal fun <T> PreviewParameterProvider<T>.namedValues(): List<Pair<String, T>> {
    if (this is NamedPreviewParameterProvider<T>) return namesAndValues.toList()
    return values
        .mapIndexed { index, value -> (getDisplayName(index = index) ?: defaultPreviewName(value = value)) to value }
        .toList()
}

internal fun defaultPreviewName(value: Any?): String =
    if (value is Enum<*>) value.name else value.toString()
