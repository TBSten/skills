import kotlin.math.roundToLong

/** A number rounded to 2 decimal places, short enough to sit next to a slider. */
internal fun Float.toPreviewLabel(): String = toDouble().toPreviewLabel()

/** A number rounded to 2 decimal places, short enough to sit next to a slider. */
internal fun Double.toPreviewLabel(): String = ((this * 100).roundToLong() / 100.0).toString()
