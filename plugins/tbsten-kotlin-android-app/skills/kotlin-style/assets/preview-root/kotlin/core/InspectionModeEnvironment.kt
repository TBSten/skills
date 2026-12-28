import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.platform.LocalInspectionMode

/**
 * `LocalInspectionMode`: turn it off to see the branch a composable takes outside of previews
 * (e.g. a real image instead of a placeholder).
 */
internal object InspectionModeEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val switch = parameterFactory(
            name = "inspectionMode",
            default = LocalInspectionMode.current,
        ) { value, onValueChange ->
            PreviewSwitchEditor(
                checked = value,
                onCheckedChange = onValueChange,
            )
        }
        val inspectionMode = switch()
        CompositionLocalProvider(
            LocalInspectionMode provides inspectionMode,
            content = content,
        )
    }
}
