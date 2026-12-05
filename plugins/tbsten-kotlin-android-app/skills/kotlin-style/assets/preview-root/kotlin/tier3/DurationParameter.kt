import kotlin.math.roundToLong
import kotlin.time.Duration
import kotlin.time.Duration.Companion.milliseconds
import kotlin.time.Duration.Companion.seconds

/**
 * A `Duration` in interactive preview: on a slider, 0..10 seconds, unless the call says otherwise.
 * Typed and stepped in milliseconds.
 *
 * ## Example
 *
 * ```kotlin
 * elapsed = durationParameter(
 *     default = 90.seconds,
 *     range = Duration.ZERO..1.hours,
 *     name = "elapsed",
 * ),
 * ```
 */
val PreviewRootScope.durationParameter: PreviewRangedParameterFactory<Duration>
    get() = rangedParameterFactory(
        name = "duration",
        default = Duration.ZERO,
        range = Duration.ZERO..10.seconds,
        number = PreviewNumber(
            toDouble = { it.inWholeMilliseconds.toDouble() },
            fromDouble = { it.roundToLong().milliseconds },
            step = 100.0,
            label = Duration::toString,
        ),
    )
