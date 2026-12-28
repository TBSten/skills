import androidx.compose.runtime.Composable

/**
 * A list whose size is changed in interactive preview:
 * 0 for the empty state, 1 for a single item, many for scrolling.
 *
 * ## Example
 *
 * ```kotlin
 * items = listParameter(name = "items") { index -> "Item $index" },
 * ```
 */
@Composable
fun <T> PreviewRootScope.listParameter(
    name: String,
    size: Int = 3,
    maxSize: Int = 50,
    item: (index: Int) -> T,
): List<T> {
    val currentSize = intParameter(
        default = size,
        range = 0..maxSize,
        name = "$name size",
    )
    return List(
        size = currentSize,
        init = item,
    )
}
