import androidx.compose.material.ContentAlpha
import androidx.compose.material.LocalContentAlpha
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider

/** `LocalContentAlpha`: the emphasis of texts and icons (high, medium, disabled). */
internal object ContentAlphaEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val contentAlpha = choiceParameter(
            default = LocalContentAlpha.current,
            hints = listOf(
                "high" to ContentAlpha.high,
                "medium" to ContentAlpha.medium,
                "disabled" to ContentAlpha.disabled,
            ),
            name = "contentAlpha",
        )
        CompositionLocalProvider(
            LocalContentAlpha provides contentAlpha,
            content = content,
        )
    }
}
