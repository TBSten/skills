import androidx.compose.material3.LocalTextStyle
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider

/** `LocalTextStyle`: the style texts take when they are not given one. */
internal object TextStyleEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val textStyle = choiceParameter(
            default = LocalTextStyle.current,
            hints = themeTextStyleHints(),
            name = "textStyle",
        )
        CompositionLocalProvider(
            LocalTextStyle provides textStyle,
            content = content,
        )
    }
}
