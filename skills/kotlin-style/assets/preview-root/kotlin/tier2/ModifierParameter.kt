import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/**
 * A `Modifier` picked in interactive preview, to see how a composable follows the size its caller gives.
 *
 * ## Example
 *
 * ```kotlin
 * modifier = modifierParameter(),
 * ```
 */
val PreviewRootScope.modifierParameter: PreviewParameterFactory<Modifier>
    get() = parameterFactory(
        name = "modifier",
        default = Modifier,
        hints = ModifierHints,
    )

private val ModifierHints: List<Pair<String, Modifier>> = listOf(
    "None" to Modifier,
    "fillMaxWidth" to Modifier.fillMaxWidth(),
    "fillMaxSize" to Modifier.fillMaxSize(),
    "width 120" to Modifier.width(width = 120.dp),
    "size 48" to Modifier.size(size = 48.dp),
    "size 240" to Modifier.size(size = 240.dp),
    "padding 16" to Modifier.padding(all = 16.dp),
)
