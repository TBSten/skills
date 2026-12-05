import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

/**
 * A color picked in interactive preview from the colors of the theme and a few plain ones.
 * `Color.Unspecified` can be the default.
 *
 * ## Example
 *
 * ```kotlin
 * tint = colorParameter(
 *     default = MaterialTheme.colorScheme.primary,
 *     name = "tint",
 * ),
 * ```
 */
val PreviewRootScope.colorParameter: PreviewParameterFactory<Color>
    @Composable
    get() = parameterFactory(
        name = "color",
        default = Color.Unspecified,
        hints = themeColorHints() + PlainColors,
    ) { value, _ ->
        // 候補は名前で並ぶので、いま選ばれている色そのものを見せる
        Box(
            modifier = Modifier
                .size(size = 24.dp)
                .background(color = value)
                .border(
                    width = 1.dp,
                    color = Color.Gray,
                ),
        )
    }

private val PlainColors = listOf(
    "Black" to Color.Black,
    "White" to Color.White,
    "Red" to Color.Red,
    "Transparent" to Color.Transparent,
)
