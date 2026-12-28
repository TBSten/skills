import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.contentColorFor
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.isSpecified

/**
 * A background color of the theme behind the preview, with the content color that goes with it,
 * as a `Surface` or a `Scaffold` of the app would provide. Nothing is drawn by default.
 */
internal object BackgroundEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val background = choiceParameter(
            default = Color.Unspecified,
            hints = themeColorHints(),
            name = "background",
        )
        val contentColor = if (background.isSpecified) {
            contentColorFor(backgroundColor = background)
        } else {
            LocalContentColor.current
        }
        CompositionLocalProvider(LocalContentColor provides contentColor) {
            // Box は色が無いときも置いたままにする。出し入れすると中身の状態 (パラメータの値) が消える
            Box(modifier = if (background.isSpecified) Modifier.background(color = background) else Modifier) {
                content()
            }
        }
    }
}
