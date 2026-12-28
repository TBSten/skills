import androidx.compose.runtime.Composable

/**
 * A [PreviewParameterFactory] of numbers picked in a range,
 * made by [PreviewRootScope.rangedParameterFactory].
 * Chain [slider], [field] or [stepper] to change how the number is changed.
 *
 * ## Example
 *
 * ```kotlin
 * Stars(
 *     count = intParameter(
 *         default = 3,
 *         range = 0..5,
 *     ),
 *     page = intParameter.stepper(name = "page"),
 *     highlighted = intParameter.range(range = 0..5).nullable(name = "highlighted"),
 * )
 * ```
 */
class PreviewRangedParameterFactory<T : Comparable<T>> internal constructor(
    private val scope: PreviewRootScope,
    private val name: String,
    private val default: T,
    private val range: ClosedRange<T>,
    private val hints: List<Pair<String, T>>,
    private val number: PreviewNumber<T>,
    private val style: PreviewNumberStyle,
) : PreviewParameterFactory<T>(
    scope = scope,
    name = name,
    default = default,
    hints = hints,
    choiceStyle = PreviewChoiceStyle.Auto,
    editor = { value, onValueChange ->
        val start = number.toDouble(range.start)
        val position = number.toDouble(value)
        PreviewNumberEditor(
            style = style,
            // Dp.Unspecified などは数にならない。slider は端に置き、表示は label に任せる
            value = if (position.isNaN()) start else position,
            range = start..number.toDouble(range.endInclusive),
            step = number.step,
            label = number.label(value),
            onValueChange = { onValueChange(number.fromDouble(it)) },
        )
    },
) {
    /** This kind with another range. Chain it before `nullable` or `state`. */
    fun range(range: ClosedRange<T>): PreviewRangedParameterFactory<T> = PreviewRangedParameterFactory(
        scope = scope,
        name = name,
        default = default,
        range = range,
        hints = hints,
        number = number,
        style = style,
    )

    /** This kind dragged on a slider. */
    val slider: PreviewRangedParameterFactory<T>
        get() = withStyle(style = PreviewNumberStyle.Slider)

    /** This kind typed into a field. */
    val field: PreviewRangedParameterFactory<T>
        get() = withStyle(style = PreviewNumberStyle.Field)

    /** This kind stepped with - and +. */
    val stepper: PreviewRangedParameterFactory<T>
        get() = withStyle(style = PreviewNumberStyle.Stepper)

    /** The value picked in [range]; [default] until it is changed, and in a static preview. */
    @Composable
    operator fun invoke(
        default: T,
        range: ClosedRange<T>,
        name: String = this.name,
        hints: List<Pair<String, T>> = emptyList(),
    ): T {
        val ranged = range(range = range)
        return ranged(
            default = default,
            name = name,
            hints = hints,
        )
    }

    private fun withStyle(style: PreviewNumberStyle): PreviewRangedParameterFactory<T> = PreviewRangedParameterFactory(
        scope = scope,
        name = name,
        default = default,
        range = range,
        hints = hints,
        number = number,
        style = style,
    )
}
