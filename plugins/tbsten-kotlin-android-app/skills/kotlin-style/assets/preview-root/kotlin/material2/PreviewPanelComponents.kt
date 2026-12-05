import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.MaterialTheme
import androidx.compose.material.OutlinedTextField
import androidx.compose.material.Slider
import androidx.compose.material.Surface
import androidx.compose.material.Switch
import androidx.compose.material.Text
import androidx.compose.material.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp

// パネルと editor が使う Material の部品はここだけに置く。Material 3 版と差し替えられるようにするため

@Composable
internal fun PanelSurface(
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit,
) {
    Surface(
        elevation = 4.dp,
        modifier = modifier,
        content = content,
    )
}

@Composable
internal fun PanelText(
    text: String,
    modifier: Modifier = Modifier,
) {
    Text(
        text = text,
        style = MaterialTheme.typography.body2,
        modifier = modifier,
    )
}

@Composable
internal fun PanelCaption(text: String) {
    Text(
        text = text,
        style = MaterialTheme.typography.caption,
    )
}

@Composable
internal fun PanelTextButton(
    text: String,
    onClick: () -> Unit,
) {
    TextButton(onClick = onClick) {
        Text(text = text)
    }
}

@Composable
internal fun PanelSlider(
    value: Float,
    range: ClosedFloatingPointRange<Float>,
    onValueChange: (Float) -> Unit,
    modifier: Modifier = Modifier,
) {
    Slider(
        value = value,
        onValueChange = onValueChange,
        valueRange = range,
        modifier = modifier,
    )
}

@Composable
internal fun PanelSwitch(
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
) {
    Switch(
        checked = checked,
        onCheckedChange = onCheckedChange,
    )
}

// 新しい material は value を渡す OutlinedTextField を deprecated にした。
// state を渡す版が無い古い material のプロジェクトにも入れられるよう、どの版にもある value の版を使う
@Suppress("DEPRECATION")
@Composable
internal fun PanelTextField(
    value: String,
    onValueChange: (String) -> Unit,
    keyboardType: KeyboardType,
    modifier: Modifier = Modifier,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        keyboardOptions = KeyboardOptions(keyboardType = keyboardType),
        modifier = modifier,
    )
}
