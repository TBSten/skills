import androidx.compose.runtime.Composable

/**
 * An editor that turns a flag on and off.
 * Use it as the `editor` of your own parameter kind.
 */
@Composable
fun PreviewSwitchEditor(
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
) {
    PanelSwitch(
        checked = checked,
        onCheckedChange = onCheckedChange,
    )
}
