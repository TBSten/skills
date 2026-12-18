import androidx.compose.runtime.Composable
import androidx.compose.runtime.MutableState

/**
 * [default], or one of [hints] (label to value) picked in interactive preview, laid out as [style].
 * The quickest parameter for a type of your own: list the values worth looking at.
 *
 * ## Example
 *
 * ```kotlin
 * user = choiceParameter(
 *     default = User.Sample,
 *     hints = listOf(
 *         "Guest" to User.Guest,
 *         "Long name" to User.Sample.copy(name = "a".repeat(n = 100)),
 *     ),
 *     name = "user",
 * ),
 * ```
 */
@Composable
fun <T> PreviewRootScope.choiceParameter(
    default: T,
    hints: List<Pair<String, T>>,
    name: String = "choice",
    style: PreviewChoiceStyle = PreviewChoiceStyle.Auto,
): T {
    val factory = parameterFactory(
        name = name,
        default = default,
        choiceStyle = style,
    )
    return factory(hints = hints)
}

/** [choiceParameter] as a state, for a pair of `selected` and `onSelect` (tabs, radio buttons). */
@Composable
fun <T> PreviewRootScope.choiceParameterState(
    default: T,
    hints: List<Pair<String, T>>,
    name: String = "choice",
    style: PreviewChoiceStyle = PreviewChoiceStyle.Auto,
): MutableState<T> = parameterFactory(
    name = name,
    default = default,
    choiceStyle = style,
).state(hints = hints)
