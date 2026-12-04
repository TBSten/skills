import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.platform.UriHandler

/** `LocalUriHandler`: a link opened by the preview is shown in the panel as an event instead of leaving the preview. */
internal object UriHandlerEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val uriHandler = remember { LoggingUriHandler(log = ::logEvent) }
        CompositionLocalProvider(
            LocalUriHandler provides uriHandler,
            content = content,
        )
    }
}

private class LoggingUriHandler(
    private val log: (String) -> Unit,
) : UriHandler {
    override fun openUri(uri: String) {
        log("openUri($uri)")
    }
}
