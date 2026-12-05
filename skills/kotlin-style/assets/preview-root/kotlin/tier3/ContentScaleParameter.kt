import androidx.compose.ui.layout.ContentScale

/**
 * A `ContentScale` picked in interactive preview.
 *
 * ## Example
 *
 * ```kotlin
 * contentScale = contentScaleParameter(default = ContentScale.Crop),
 * ```
 */
val PreviewRootScope.contentScaleParameter: PreviewParameterFactory<ContentScale>
    get() = parameterFactory(
        name = "contentScale",
        default = ContentScale.Fit,
        hints = listOf(
            "Fit" to ContentScale.Fit,
            "Crop" to ContentScale.Crop,
            "FillBounds" to ContentScale.FillBounds,
            "FillWidth" to ContentScale.FillWidth,
            "FillHeight" to ContentScale.FillHeight,
            "Inside" to ContentScale.Inside,
            "None" to ContentScale.None,
        ),
    )
