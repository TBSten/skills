import androidx.compose.ui.text.style.TextAlign

/**
 * A `TextAlign` picked in interactive preview.
 *
 * ## Example
 *
 * ```kotlin
 * textAlign = textAlignParameter(default = TextAlign.Center),
 * ```
 */
val PreviewRootScope.textAlignParameter: PreviewParameterFactory<TextAlign>
    get() = parameterFactory(
        name = "textAlign",
        default = TextAlign.Start,
        hints = listOf(
            "Start" to TextAlign.Start,
            "Center" to TextAlign.Center,
            "End" to TextAlign.End,
            "Justify" to TextAlign.Justify,
        ),
    )
