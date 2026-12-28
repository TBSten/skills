import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.ui.unit.dp

/**
 * A `PaddingValues` picked in interactive preview: none, even ones, and an uneven one.
 *
 * ## Example
 *
 * ```kotlin
 * contentPadding = paddingParameter(
 *     default = PaddingValues(all = 16.dp),
 *     name = "contentPadding",
 * ),
 * ```
 */
val PreviewRootScope.paddingParameter: PreviewParameterFactory<PaddingValues>
    get() = parameterFactory(
        name = "padding",
        default = PaddingValues(all = 0.dp),
        hints = PaddingHints,
    )

private val PaddingHints = listOf(
    "0" to PaddingValues(all = 0.dp),
    "8" to PaddingValues(all = 8.dp),
    "16" to PaddingValues(all = 16.dp),
    "32" to PaddingValues(all = 32.dp),
    "H 24 / V 8" to PaddingValues(
        horizontal = 24.dp,
        vertical = 8.dp,
    ),
    "Bottom 80" to PaddingValues(bottom = 80.dp),
)
