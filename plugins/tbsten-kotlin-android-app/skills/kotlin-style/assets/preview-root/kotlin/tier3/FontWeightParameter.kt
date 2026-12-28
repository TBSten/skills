import androidx.compose.ui.text.font.FontWeight

/**
 * A `FontWeight` picked in interactive preview, from thin (100) to black (900).
 *
 * ## Example
 *
 * ```kotlin
 * fontWeight = fontWeightParameter(default = FontWeight.Bold),
 * ```
 */
val PreviewRootScope.fontWeightParameter: PreviewParameterFactory<FontWeight>
    get() = parameterFactory(
        name = "fontWeight",
        default = FontWeight.Normal,
        hints = listOf(
            "Thin" to FontWeight.Thin,
            "Light" to FontWeight.Light,
            "Normal" to FontWeight.Normal,
            "Medium" to FontWeight.Medium,
            "SemiBold" to FontWeight.SemiBold,
            "Bold" to FontWeight.Bold,
            "Black" to FontWeight.Black,
        ),
    )
