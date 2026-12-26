import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType

/**
 * An editor that types a text; pass [keyboardType] for numbers.
 * Use it as the `editor` of your own parameter kind.
 */
@Composable
fun PreviewTextEditor(
    value: String,
    onValueChange: (String) -> Unit,
    keyboardType: KeyboardType = KeyboardType.Text,
) {
    PanelTextField(
        value = value,
        onValueChange = onValueChange,
        keyboardType = keyboardType,
        modifier = Modifier.fillMaxWidth(),
    )
}
