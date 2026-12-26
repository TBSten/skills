import androidx.compose.foundation.layout.Row
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.text.input.KeyboardType
import kotlin.math.roundToLong

/**
 * An editor that changes a number in [range] as [style] says, and shows [label] for it.
 * Use it as the `editor` of your own parameter kind.
 *
 * @param step The stepper moves by it, and a whole step makes the field take whole numbers.
 */
@Composable
fun PreviewNumberEditor(
    style: PreviewNumberStyle,
    value: Double,
    range: ClosedFloatingPointRange<Double>,
    step: Double,
    label: String,
    onValueChange: (Double) -> Unit,
) {
    when (style) {
        PreviewNumberStyle.Slider -> PreviewSliderEditor(
            value = value.toFloat(),
            range = range.start.toFloat()..range.endInclusive.toFloat(),
            label = label,
            onValueChange = { onValueChange(it.toDouble()) },
        )
        PreviewNumberStyle.Field -> NumberField(
            value = value,
            range = range,
            isWhole = step.isWhole(),
            onValueChange = onValueChange,
        )
        PreviewNumberStyle.Stepper -> NumberStepper(
            value = value,
            range = range,
            step = step,
            label = label,
            onValueChange = onValueChange,
        )
    }
}

@Composable
private fun NumberField(
    value: Double,
    range: ClosedFloatingPointRange<Double>,
    isWhole: Boolean,
    onValueChange: (Double) -> Unit,
) {
    // 打っている途中の "" や "-" は数にならない。確定した値とは別に、打った文字を持つ
    var typed by remember(value) {
        mutableStateOf(if (isWhole) value.roundToLong().toString() else value.toPreviewLabel())
    }
    PreviewTextEditor(
        value = typed,
        onValueChange = { text ->
            typed = text
            text.toDoubleOrNull()?.let { onValueChange(it.coerceIn(range)) }
        },
        keyboardType = KeyboardType.Number,
    )
}

@Composable
private fun NumberStepper(
    value: Double,
    range: ClosedFloatingPointRange<Double>,
    step: Double,
    label: String,
    onValueChange: (Double) -> Unit,
) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        PanelTextButton(
            text = "-",
            onClick = { onValueChange((value - step).coerceIn(range)) },
        )
        PanelText(text = label)
        PanelTextButton(
            text = "+",
            onClick = { onValueChange((value + step).coerceIn(range)) },
        )
    }
}

private fun Double.isWhole(): Boolean = this == roundToLong().toDouble()
