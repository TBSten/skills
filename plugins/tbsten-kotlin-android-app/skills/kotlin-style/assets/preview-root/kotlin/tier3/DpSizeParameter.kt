import androidx.compose.foundation.layout.Column
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import kotlin.math.roundToInt

/**
 * A `DpSize` picked with a slider for the width and one for the height in interactive preview, each 0.dp..400.dp.
 *
 * ## Example
 *
 * ```kotlin
 * size = dpSizeParameter(
 *     default = DpSize(
 *         width = 120.dp,
 *         height = 80.dp,
 *     ),
 * ),
 * ```
 */
val PreviewRootScope.dpSizeParameter: PreviewParameterFactory<DpSize>
    get() = parameterFactory(
        name = "size",
        default = DpSize.Zero,
    ) { value, onValueChange ->
        Column {
            PreviewSliderEditor(
                value = value.width.value,
                range = 0f..MaxDp,
                label = "w ${value.width.value.roundToInt()}.dp",
                onValueChange = { onValueChange(value.copy(width = it.roundToInt().dp)) },
            )
            PreviewSliderEditor(
                value = value.height.value,
                range = 0f..MaxDp,
                label = "h ${value.height.value.roundToInt()}.dp",
                onValueChange = { onValueChange(value.copy(height = it.roundToInt().dp)) },
            )
        }
    }

private const val MaxDp = 400f
