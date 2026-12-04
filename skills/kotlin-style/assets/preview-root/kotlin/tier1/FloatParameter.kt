/**
 * A number in interactive preview: on a slider, 0f..1f (a progress, an alpha, a fraction), unless the call says otherwise.
 *
 * ## Example
 *
 * ```kotlin
 * progress = floatParameter(
 *     default = 0.3f,
 *     name = "progress",
 * ),
 * ```
 */
val PreviewRootScope.floatParameter: PreviewRangedParameterFactory<Float>
    get() = rangedParameterFactory(
        name = "number",
        default = 0f,
        range = 0f..1f,
        number = PreviewNumber(
            toDouble = Float::toDouble,
            fromDouble = Double::toFloat,
            step = 0.1,
            label = Float::toPreviewLabel,
        ),
    )
