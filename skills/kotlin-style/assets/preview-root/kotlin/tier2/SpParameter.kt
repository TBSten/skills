import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.isSpecified
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt

/**
 * A text size picked 1.sp at a time with a slider in interactive preview, 8.sp..64.sp.
 * `TextUnit.Unspecified` can be the default; it stays until the slider is moved.
 *
 * ## Example
 *
 * ```kotlin
 * fontSize = spParameter(
 *     default = 16.sp,
 *     name = "fontSize",
 * ),
 * ```
 */
val PreviewRootScope.spParameter: PreviewParameterFactory<TextUnit>
    get() = parameterFactory(
        name = "fontSize",
        default = 14.sp,
    ) { value, onValueChange ->
        PreviewSliderEditor(
            value = if (value.isSpecified) value.value else MinSp,
            range = MinSp..MaxSp,
            label = if (value.isSpecified) "${value.value.roundToInt()}.sp" else "Unspecified",
            onValueChange = { onValueChange(it.roundToInt().sp) },
        )
    }

private const val MinSp = 8f
private const val MaxSp = 64f
