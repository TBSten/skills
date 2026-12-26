import androidx.compose.ui.Alignment

/**
 * An `Alignment` picked in interactive preview from the nine positions.
 *
 * ## Example
 *
 * ```kotlin
 * contentAlignment = alignmentParameter(default = Alignment.Center),
 * ```
 */
val PreviewRootScope.alignmentParameter: PreviewParameterFactory<Alignment>
    get() = parameterFactory(
        name = "alignment",
        default = Alignment.TopStart,
        hints = listOf(
            "TopStart" to Alignment.TopStart,
            "TopCenter" to Alignment.TopCenter,
            "TopEnd" to Alignment.TopEnd,
            "CenterStart" to Alignment.CenterStart,
            "Center" to Alignment.Center,
            "CenterEnd" to Alignment.CenterEnd,
            "BottomStart" to Alignment.BottomStart,
            "BottomCenter" to Alignment.BottomCenter,
            "BottomEnd" to Alignment.BottomEnd,
        ),
    )

/** An `Alignment.Horizontal` picked in interactive preview (the `horizontalAlignment` of a `Column`). */
val PreviewRootScope.horizontalAlignmentParameter: PreviewParameterFactory<Alignment.Horizontal>
    get() = parameterFactory(
        name = "horizontalAlignment",
        default = Alignment.Start,
        hints = listOf(
            "Start" to Alignment.Start,
            "CenterHorizontally" to Alignment.CenterHorizontally,
            "End" to Alignment.End,
        ),
    )

/** An `Alignment.Vertical` picked in interactive preview (the `verticalAlignment` of a `Row`). */
val PreviewRootScope.verticalAlignmentParameter: PreviewParameterFactory<Alignment.Vertical>
    get() = parameterFactory(
        name = "verticalAlignment",
        default = Alignment.Top,
        hints = listOf(
            "Top" to Alignment.Top,
            "CenterVertically" to Alignment.CenterVertically,
            "Bottom" to Alignment.Bottom,
        ),
    )
