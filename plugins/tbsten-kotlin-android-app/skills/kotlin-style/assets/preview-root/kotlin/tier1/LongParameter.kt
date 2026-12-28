import kotlin.math.roundToLong

/**
 * A whole number in interactive preview: typed, unless the call says otherwise.
 * Typed rather than dragged, because a Long is usually an id, a count or a timestamp that a slider cannot hit.
 *
 * ## Example
 *
 * ```kotlin
 * viewCount = longParameter(
 *     default = 1_234,
 *     name = "viewCount",
 * ),
 * ```
 */
val PreviewRootScope.longParameter: PreviewRangedParameterFactory<Long>
    get() = rangedParameterFactory(
        name = "number",
        default = 0L,
        range = Long.MIN_VALUE..Long.MAX_VALUE,
        number = PreviewNumber(
            toDouble = Long::toDouble,
            fromDouble = Double::roundToLong,
            step = 1.0,
            label = Long::toString,
        ),
        style = PreviewNumberStyle.Field,
        hints = LongHints,
    )

private val LongHints = listOf(
    "0" to 0L,
    "Max" to Long.MAX_VALUE,
)
