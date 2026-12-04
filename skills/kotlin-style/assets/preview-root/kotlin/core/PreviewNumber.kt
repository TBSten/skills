/**
 * How a kind of number is put on a slider, typed and shown,
 * so one description gives the kind every [PreviewNumberStyle].
 *
 * ## Example
 *
 * ```kotlin
 * PreviewNumber(
 *     toDouble = { it.value.toDouble() },
 *     fromDouble = { it.roundToInt().dp },
 *     step = 1.0,
 *     label = { "${it.value.roundToInt()}.dp" },
 * )
 * ```
 *
 * @param step The smallest change that matters: the stepper moves by it, and a whole step makes the field take whole numbers.
 * @param label The value as shown next to the slider and the stepper, with its unit.
 */
class PreviewNumber<T>(
    val toDouble: (T) -> Double,
    val fromDouble: (Double) -> T,
    val step: Double,
    val label: (T) -> String,
)
