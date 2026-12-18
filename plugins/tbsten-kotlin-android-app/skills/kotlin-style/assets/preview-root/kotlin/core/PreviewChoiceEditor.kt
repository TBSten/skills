import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.rememberScrollState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/**
 * An editor that picks one of [choices] (label to value), laid out as [style].
 * Use it as the `editor` of your own parameter kind.
 */
@Composable
fun <T> PreviewChoiceEditor(
    choices: List<Pair<String, T>>,
    selected: T,
    onSelect: (T) -> Unit,
    style: PreviewChoiceStyle = PreviewChoiceStyle.Auto,
) {
    when (style) {
        PreviewChoiceStyle.Auto -> PreviewChoiceEditor(
            choices = choices,
            selected = selected,
            onSelect = onSelect,
            style = if (choices.size <= MaxChoicesInRow) PreviewChoiceStyle.Row else PreviewChoiceStyle.Dropdown,
        )
        PreviewChoiceStyle.Row -> ChoiceRow(
            choices = choices,
            selected = selected,
            onSelect = onSelect,
        )
        PreviewChoiceStyle.Dropdown -> ChoiceDropdown(
            choices = choices,
            selected = selected,
            onSelect = onSelect,
        )
        PreviewChoiceStyle.Radio -> ChoiceList(
            choices = choices,
            selected = selected,
            onSelect = onSelect,
        )
    }
}

@Composable
private fun <T> ChoiceRow(
    choices: List<Pair<String, T>>,
    selected: T,
    onSelect: (T) -> Unit,
) {
    Row(
        horizontalArrangement = Arrangement.spacedBy(space = 4.dp),
        modifier = Modifier.horizontalScroll(state = rememberScrollState()),
    ) {
        choices.forEach { (label, value) ->
            PanelTextButton(
                text = if (value == selected) "✓ $label" else label,
                onClick = { onSelect(value) },
            )
        }
    }
}

/** Unfolds in place instead of opening a popup: a popup may not show in a preview. */
@Composable
private fun <T> ChoiceDropdown(
    choices: List<Pair<String, T>>,
    selected: T,
    onSelect: (T) -> Unit,
) {
    var expanded by remember { mutableStateOf(false) }
    Column {
        PanelTextButton(
            text = "${choices.firstOrNull { it.second == selected }?.first ?: "-"} ${if (expanded) "▴" else "▾"}",
            onClick = { expanded = !expanded },
        )
        if (expanded) {
            ChoiceList(
                choices = choices,
                selected = selected,
                onSelect = { value ->
                    onSelect(value)
                    expanded = false
                },
            )
        }
    }
}

@Composable
private fun <T> ChoiceList(
    choices: List<Pair<String, T>>,
    selected: T,
    onSelect: (T) -> Unit,
) {
    Column {
        choices.forEach { (label, value) ->
            PanelTextButton(
                text = if (value == selected) "◉ $label" else "○ $label",
                onClick = { onSelect(value) },
            )
        }
    }
}

private const val MaxChoicesInRow = 4
