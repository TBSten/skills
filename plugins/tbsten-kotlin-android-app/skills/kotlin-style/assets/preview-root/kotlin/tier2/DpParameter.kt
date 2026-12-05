import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.isSpecified
import kotlin.math.roundToInt

/**
 * A size in interactive preview: 1.dp at a time on a slider, 0.dp..400.dp, unless the call says otherwise.
 * `Dp.Unspecified` can be the default; it stays until the value is changed.
 *
 * ## Example
 *
 * ```kotlin
 * iconSize = dpParameter(
 *     default = 24.dp,
 *     range = 16.dp..96.dp,
 *     name = "iconSize",
 * ),
 * ```
 */
val PreviewRootScope.dpParameter: PreviewRangedParameterFactory<Dp>
    get() = rangedParameterFactory(
        name = "size",
        default = 0.dp,
        range = 0.dp..400.dp,
        number = PreviewNumber(
            toDouble = { it.value.toDouble() },
            fromDouble = { it.roundToInt().dp },
            step = 1.0,
            label = { if (it.isSpecified) "${it.value.roundToInt()}.dp" else "Unspecified" },
        ),
    )
