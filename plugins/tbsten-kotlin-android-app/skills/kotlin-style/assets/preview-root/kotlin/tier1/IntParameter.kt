import kotlin.math.roundToInt

/**
 * A whole number in interactive preview: on a slider, 0..100, unless the call says otherwise.
 *
 * ## Example
 *
 * ```kotlin
 * count = intParameter(
 *     default = 3,
 *     range = 0..5,
 * ),
 * page = intParameter.stepper(name = "page"),
 * ```
 */
val PreviewRootScope.intParameter: PreviewRangedParameterFactory<Int>
    get() = rangedParameterFactory(
        name = "number",
        default = 0,
        range = 0..100,
        number = PreviewNumber(
            toDouble = Int::toDouble,
            fromDouble = Double::roundToInt,
            step = 1.0,
            label = Int::toString,
        ),
    )
