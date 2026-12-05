import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.runtime.staticCompositionLocalOf

/**
 * Wraps every preview: applies the app theme and gives [PreviewRootScope],
 * whose parameters and events can be changed and seen in interactive preview.
 * Well-known CompositionLocals (density, font scale, layout direction, ...) become controls by themselves.
 *
 * ## Example
 *
 * ```kotlin
 * @Preview
 * @Composable
 * private fun MyButtonPreview() = PreviewRoot {
 *     MyButton(
 *         text = stringParameter(default = "Click me"),
 *         enabled = booleanParameter(name = "enabled"),
 *         onClick = event(name = "onClick"),
 *     )
 * }
 * ```
 */
@Composable
fun PreviewRoot(
    content: @Composable PreviewRootScope.() -> Unit,
) {
    val state = remember { PreviewRootState() }
    val controlsEnabled = LocalPreviewControlsEnabled.current
    state.environmentScope.ProvideEnvironments(environments = ThemePreviewEnvironments) {
        AppTheme {
            PreviewRootLayout(
                content = {
                    // 中身にだけ掛ける。パネルにまで density や RTL が効くと、操作しづらくなる
                    state.environmentScope.ProvideEnvironments(environments = ContentPreviewEnvironments) {
                        state.scope.content()
                    }
                },
                panel = {
                    if (controlsEnabled) {
                        PreviewControlPanel(state = state)
                    }
                },
            )
        }
    }
}

/**
 * Provide `false` to hide the control panel of every [PreviewRoot] below,
 * e.g. around the previews rendered by snapshot tests.
 */
val LocalPreviewControlsEnabled = staticCompositionLocalOf { true }

private val ContentPreviewEnvironments = CommonPreviewEnvironments + MaterialPreviewEnvironments + ProjectPreviewEnvironments
