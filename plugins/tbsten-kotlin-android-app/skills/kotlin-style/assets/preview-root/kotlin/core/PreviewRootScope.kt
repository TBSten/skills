import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.snapshots.SnapshotStateList

/**
 * The receiver of [PreviewRoot]'s content.
 * Each kind of value (`stringParameter`, `intParameter`, ...) is an extension property made by [parameterFactory],
 * one kind per file, so a new kind is added without touching this class.
 */
@Stable
class PreviewRootScope internal constructor(
    private val events: SnapshotStateList<String>,
) {
    internal val controls = mutableStateListOf<PreviewControl<*>>()

    /**
     * Makes a kind of parameter: a value that can be changed from the control panel in interactive preview.
     * Define it as an extension property; `nullable`, `state` and the choice styles then come for free.
     *
     * ## Example
     *
     * ```kotlin
     * val PreviewRootScope.ratingParameter: PreviewParameterFactory<Rating>
     *     get() = parameterFactory(
     *         name = "rating",
     *         default = Rating.Zero,
     *     ) { value, onValueChange ->
     *         RatingBar(
     *             rating = value,
     *             onRatingChange = onValueChange,
     *         )
     *     }
     * ```
     *
     * @param name The label in the panel, unless the call gives its own.
     * @param default The value of a static preview, unless the call gives its own.
     * @param hints Named values (label to value) every parameter of this kind offers, after the hints of the call.
     * @param choiceStyle How the hints are laid out.
     * @param editor What the panel shows above the hints. Show `value`, and call `onValueChange` to change it.
     * Leave it out for a kind that is only picked from hints.
     */
    fun <T> parameterFactory(
        name: String,
        default: T,
        hints: List<Pair<String, T>> = emptyList(),
        choiceStyle: PreviewChoiceStyle = PreviewChoiceStyle.Auto,
        editor: @Composable (
            value: T,
            onValueChange: (T) -> Unit,
        ) -> Unit = { _, _ -> /* hints から選ぶだけの種別は、editor に何も出さない */ },
    ): PreviewParameterFactory<T> = PreviewParameterFactory(
        scope = this,
        name = name,
        default = default,
        hints = hints,
        choiceStyle = choiceStyle,
        editor = editor,
    )

    /**
     * [parameterFactory] for a kind of number: the call can narrow the range (`intParameter(default = 3, range = 1..5)`),
     * and `slider`, `field` and `stepper` change how the number is changed.
     *
     * ## Example
     *
     * ```kotlin
     * val PreviewRootScope.intParameter: PreviewRangedParameterFactory<Int>
     *     get() = rangedParameterFactory(
     *         name = "number",
     *         default = 0,
     *         range = 0..100,
     *         number = PreviewNumber(
     *             toDouble = Int::toDouble,
     *             fromDouble = Double::roundToInt,
     *             step = 1.0,
     *             label = Int::toString,
     *         ),
     *     )
     * ```
     *
     * @param style How the number is changed unless the call chains another one.
     */
    fun <T : Comparable<T>> rangedParameterFactory(
        name: String,
        default: T,
        range: ClosedRange<T>,
        number: PreviewNumber<T>,
        style: PreviewNumberStyle = PreviewNumberStyle.Slider,
        hints: List<Pair<String, T>> = emptyList(),
    ): PreviewRangedParameterFactory<T> = PreviewRangedParameterFactory(
        scope = this,
        name = name,
        default = default,
        range = range,
        hints = hints,
        number = number,
        style = style,
    )

    /**
     * Shows [event] in the panel. `event` and `valueEvent` (`valueEvent2` / `valueEvent3`) are built on this;
     * call it directly for a callback they do not fit, e.g. `{ item -> logEvent(event = "onSelect(${item.id})"); true }`.
     */
    fun logEvent(event: String) {
        events += event
        // 触り続けても溜まり続けないよう、古いものから捨てる
        if (MaxEvents < events.size) {
            events.removeRange(
                fromIndex = 0,
                toIndex = events.size - MaxEvents,
            )
        }
    }

    @Composable
    internal fun <T> control(
        name: String,
        default: T,
        hints: List<Pair<String, T>>,
        choiceStyle: PreviewChoiceStyle,
        editor: @Composable (
            value: T,
            onValueChange: (T) -> Unit,
        ) -> Unit,
    ): PreviewControl<T> {
        val control = remember {
            PreviewControl(
                name = name,
                default = default,
                hints = hints,
                choiceStyle = choiceStyle,
                editor = editor,
            )
        }
        // hints や editor が捕まえている値が変わっても、パネルが古いものを使い続けないようにする
        SideEffect {
            control.hints = hints
            control.choiceStyle = choiceStyle
            control.editor = editor
        }
        DisposableEffect(control) {
            controls += control
            onDispose { controls -= control }
        }
        return control
    }
}

private const val MaxEvents = 50
