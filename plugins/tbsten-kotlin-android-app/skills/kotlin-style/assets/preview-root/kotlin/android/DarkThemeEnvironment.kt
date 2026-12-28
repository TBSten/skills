import android.content.res.Configuration
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalConfiguration

/**
 * `LocalConfiguration`'s night mode: what `isSystemInDarkTheme()` reads,
 * so a theme that follows the system switches between light and dark.
 */
internal object DarkThemeEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val switch = parameterFactory(
            name = "darkTheme",
            default = isSystemInDarkTheme(),
        ) { value, onValueChange ->
            PreviewSwitchEditor(
                checked = value,
                onCheckedChange = onValueChange,
            )
        }
        val darkTheme = switch()
        val current = LocalConfiguration.current
        val configuration = remember(
            current,
            darkTheme,
        ) {
            Configuration(current).apply {
                val night = if (darkTheme) Configuration.UI_MODE_NIGHT_YES else Configuration.UI_MODE_NIGHT_NO
                uiMode = (uiMode and Configuration.UI_MODE_NIGHT_MASK.inv()) or night
            }
        }
        CompositionLocalProvider(
            LocalConfiguration provides configuration,
            content = content,
        )
    }
}
