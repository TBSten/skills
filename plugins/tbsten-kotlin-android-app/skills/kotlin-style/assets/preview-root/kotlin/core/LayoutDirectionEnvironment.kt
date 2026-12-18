import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.unit.LayoutDirection

/** `LocalLayoutDirection`: left-to-right, or right-to-left as in Arabic and Hebrew. */
internal object LayoutDirectionEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val layoutDirection = choiceParameter(
            default = LocalLayoutDirection.current,
            hints = listOf(
                "Ltr" to LayoutDirection.Ltr,
                "Rtl" to LayoutDirection.Rtl,
            ),
            name = "layoutDirection",
        )
        CompositionLocalProvider(
            LocalLayoutDirection provides layoutDirection,
            content = content,
        )
    }
}
