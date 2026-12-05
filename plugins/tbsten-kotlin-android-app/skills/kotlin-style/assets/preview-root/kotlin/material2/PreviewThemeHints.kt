import androidx.compose.material.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle

/** The colors of the theme, as hints of a [PreviewParameterFactory] of colors. */
@Composable
internal fun PreviewRootScope.themeColorHints(): List<Pair<String, Color>> {
    val colors = MaterialTheme.colors
    return listOf(
        "primary" to colors.primary,
        "primaryVariant" to colors.primaryVariant,
        "onPrimary" to colors.onPrimary,
        "secondary" to colors.secondary,
        "secondaryVariant" to colors.secondaryVariant,
        "surface" to colors.surface,
        "onSurface" to colors.onSurface,
        "background" to colors.background,
        "error" to colors.error,
    )
}

/** The text styles of the theme, as hints of a [PreviewParameterFactory] of text styles. */
@Composable
internal fun PreviewRootScope.themeTextStyleHints(): List<Pair<String, TextStyle>> {
    val typography = MaterialTheme.typography
    return listOf(
        "h1" to typography.h1,
        "h4" to typography.h4,
        "h5" to typography.h5,
        "h6" to typography.h6,
        "subtitle1" to typography.subtitle1,
        "subtitle2" to typography.subtitle2,
        "body1" to typography.body1,
        "body2" to typography.body2,
        "button" to typography.button,
        "caption" to typography.caption,
        "overline" to typography.overline,
    )
}
