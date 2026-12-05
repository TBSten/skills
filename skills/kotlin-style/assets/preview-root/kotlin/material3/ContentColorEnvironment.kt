import androidx.compose.material3.LocalContentColor
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider

/** `LocalContentColor`: the color texts and icons take when they are not given one. */
internal object ContentColorEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val contentColor = choiceParameter(
            default = LocalContentColor.current,
            hints = themeColorHints(),
            name = "contentColor",
        )
        CompositionLocalProvider(
            LocalContentColor provides contentColor,
            content = content,
        )
    }
}
