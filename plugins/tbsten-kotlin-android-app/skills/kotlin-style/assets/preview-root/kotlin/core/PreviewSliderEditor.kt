import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/**
 * An editor that picks a number in [range] with a slider, and shows [label] next to it.
 * Use it as the `editor` of your own parameter kind.
 */
@Composable
fun PreviewSliderEditor(
    value: Float,
    range: ClosedFloatingPointRange<Float>,
    label: String,
    onValueChange: (Float) -> Unit,
) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        PanelSlider(
            value = value,
            range = range,
            onValueChange = onValueChange,
            modifier = Modifier.weight(weight = 1f),
        )
        PanelText(
            text = label,
            modifier = Modifier.width(width = 96.dp),
        )
    }
}
