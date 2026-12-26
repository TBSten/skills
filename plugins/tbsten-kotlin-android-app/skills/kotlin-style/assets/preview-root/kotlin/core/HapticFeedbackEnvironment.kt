import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.hapticfeedback.HapticFeedback
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback

/** `LocalHapticFeedback`: a vibration cannot be felt in a preview, so it is shown in the panel as an event. */
internal object HapticFeedbackEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val hapticFeedback = remember { LoggingHapticFeedback(log = ::logEvent) }
        CompositionLocalProvider(
            LocalHapticFeedback provides hapticFeedback,
            content = content,
        )
    }
}

private class LoggingHapticFeedback(
    private val log: (String) -> Unit,
) : HapticFeedback {
    override fun performHapticFeedback(hapticFeedbackType: HapticFeedbackType) {
        log("performHapticFeedback($hapticFeedbackType)")
    }
}
