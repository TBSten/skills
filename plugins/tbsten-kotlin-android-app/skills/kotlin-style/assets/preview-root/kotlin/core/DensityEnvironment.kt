import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.Density

/** `LocalDensity`: the screen density, and the font scale of the system settings. */
internal object DensityEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val current = LocalDensity.current
        val density = scaleParameter(
            name = "density",
            default = current.density,
            range = 0.5f..4f,
        )
        val fontScale = scaleParameter(
            name = "fontScale",
            default = current.fontScale,
            range = 0.5f..2f,
        )
        CompositionLocalProvider(
            LocalDensity provides Density(
                density = density,
                fontScale = fontScale,
            ),
            content = content,
        )
    }
}

@Composable
private fun PreviewRootScope.scaleParameter(
    name: String,
    default: Float,
    range: ClosedFloatingPointRange<Float>,
): Float {
    val scale = parameterFactory(
        name = name,
        default = default,
    ) { value, onValueChange ->
        PreviewSliderEditor(
            value = value,
            range = range,
            label = value.toPreviewLabel(),
            onValueChange = onValueChange,
        )
    }
    return scale()
}
