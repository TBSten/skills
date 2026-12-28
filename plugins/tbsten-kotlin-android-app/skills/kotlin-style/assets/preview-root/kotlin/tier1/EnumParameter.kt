import androidx.compose.runtime.Composable
import androidx.compose.runtime.MutableState

/**
 * One of the entries of the enum [T], picked in interactive preview, laid out as [style].
 *
 * ## Example
 *
 * ```kotlin
 * size = enumParameter(default = ButtonSize.Medium),
 * ```
 */
@Composable
inline fun <reified T : Enum<T>> PreviewRootScope.enumParameter(
    default: T,
    name: String = "option",
    style: PreviewChoiceStyle = PreviewChoiceStyle.Auto,
): T = choiceParameter(
    default = default,
    hints = enumValues<T>().map { it.name to it },
    name = name,
    style = style,
)

/** [enumParameter] as a state, for a pair of `selected` and `onSelect` (tabs, radio buttons). */
@Composable
inline fun <reified T : Enum<T>> PreviewRootScope.enumParameterState(
    default: T,
    name: String = "option",
    style: PreviewChoiceStyle = PreviewChoiceStyle.Auto,
): MutableState<T> = choiceParameterState(
    default = default,
    hints = enumValues<T>().map { it.name to it },
    name = name,
    style = style,
)
