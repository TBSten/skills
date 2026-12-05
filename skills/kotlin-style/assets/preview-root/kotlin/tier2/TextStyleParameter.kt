import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle

/**
 * A text style picked in interactive preview from the typography of the theme.
 *
 * ## Example
 *
 * ```kotlin
 * titleStyle = textStyleParameter(
 *     default = MaterialTheme.typography.titleMedium,
 *     name = "titleStyle",
 * ),
 * ```
 */
val PreviewRootScope.textStyleParameter: PreviewParameterFactory<TextStyle>
    @Composable
    get() = parameterFactory(
        name = "textStyle",
        default = TextStyle.Default,
        hints = themeTextStyleHints(),
    )
