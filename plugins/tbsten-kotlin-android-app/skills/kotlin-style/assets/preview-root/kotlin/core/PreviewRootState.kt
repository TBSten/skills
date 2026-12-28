import androidx.compose.runtime.Stable
import androidx.compose.runtime.mutableStateListOf

/**
 * Everything one [PreviewRoot] holds: the scope of the previewed content,
 * and a second scope for [PreviewEnvironment]s so the panel can show them apart from the arguments.
 */
@Stable
internal class PreviewRootState {
    val events = mutableStateListOf<String>()
    val scope = PreviewRootScope(events = events)
    val environmentScope = PreviewRootScope(events = events)

    fun reset() {
        scope.controls.forEach { it.reset() }
        environmentScope.controls.forEach { it.reset() }
        events.clear()
    }
}
