import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle

/** The colors of the theme, as hints of a [PreviewParameterFactory] of colors. */
@Composable
internal fun PreviewRootScope.themeColorHints(): List<Pair<String, Color>> {
    val colorScheme = MaterialTheme.colorScheme
    return listOf(
        "primary" to colorScheme.primary,
        "onPrimary" to colorScheme.onPrimary,
        "primaryContainer" to colorScheme.primaryContainer,
        "secondary" to colorScheme.secondary,
        "secondaryContainer" to colorScheme.secondaryContainer,
        "tertiary" to colorScheme.tertiary,
        "surface" to colorScheme.surface,
        "onSurface" to colorScheme.onSurface,
        "surfaceVariant" to colorScheme.surfaceVariant,
        "background" to colorScheme.background,
        "error" to colorScheme.error,
    )
}

/** The text styles of the theme, as hints of a [PreviewParameterFactory] of text styles. */
@Composable
internal fun PreviewRootScope.themeTextStyleHints(): List<Pair<String, TextStyle>> {
    val typography = MaterialTheme.typography
    return listOf(
        "displayLarge" to typography.displayLarge,
        "displaySmall" to typography.displaySmall,
        "headlineLarge" to typography.headlineLarge,
        "headlineSmall" to typography.headlineSmall,
        "titleLarge" to typography.titleLarge,
        "titleMedium" to typography.titleMedium,
        "titleSmall" to typography.titleSmall,
        "bodyLarge" to typography.bodyLarge,
        "bodyMedium" to typography.bodyMedium,
        "bodySmall" to typography.bodySmall,
        "labelLarge" to typography.labelLarge,
        "labelSmall" to typography.labelSmall,
    )
}
