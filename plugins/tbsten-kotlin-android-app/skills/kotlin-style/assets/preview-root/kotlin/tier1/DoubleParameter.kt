/**
 * A number in interactive preview: on a slider, 0.0..1.0, unless the call says otherwise.
 *
 * ## Example
 *
 * ```kotlin
 * price = doubleParameter.field(
 *     default = 9.99,
 *     name = "price",
 * ),
 * ```
 */
val PreviewRootScope.doubleParameter: PreviewRangedParameterFactory<Double>
    get() = rangedParameterFactory(
        name = "number",
        default = 0.0,
        range = 0.0..1.0,
        number = PreviewNumber(
            toDouble = { it },
            fromDouble = { it },
            step = 0.1,
            label = Double::toPreviewLabel,
        ),
    )
