package com.example.ui.preview

import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/**
 * The panel under a preview. Folded by default so a static preview only shows one line;
 * in interactive preview, tap it to change the parameters and see the latest events.
 */
@Composable
internal fun PreviewControlPanel(scope: PreviewRootScope) {
    if (scope.controls.isEmpty() && scope.events.isEmpty()) return
    var expanded by remember { mutableStateOf(false) }
    Column(modifier = Modifier.fillMaxWidth()) {
        PanelHeader(
            expanded = expanded,
            events = scope.events,
            onClick = { expanded = !expanded },
        )
        if (expanded) {
            PanelBody(scope = scope)
        }
    }
}

@Composable
private fun PanelHeader(
    expanded: Boolean,
    events: List<String>,
    onClick: () -> Unit,
) {
    Text(
        text = buildString {
            append(if (expanded) "▼ " else "▶ ")
            append("Preview controls")
            events.lastOrNull()?.let { last ->
                append(" · ")
                append(last)
                append(" ×")
                append(events.count { it == last })
            }
        },
        style = MaterialTheme.typography.labelMedium,
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(all = 8.dp),
    )
}

@Composable
private fun PanelBody(scope: PreviewRootScope) {
    Column(
        verticalArrangement = Arrangement.spacedBy(space = 8.dp),
        modifier = Modifier.padding(all = 8.dp),
    ) {
        scope.controls.forEach { control ->
            when (control) {
                is PreviewControl.Text -> TextControl(control = control)
                is PreviewControl.Toggle -> ToggleControl(control = control)
            }
        }
        scope.events.takeLast(n = 5).asReversed().forEach { event ->
            Text(
                text = event,
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }
}

@Composable
private fun TextControl(control: PreviewControl.Text) {
    Column {
        OutlinedTextField(
            value = control.value,
            onValueChange = { control.value = it },
            label = { Text(text = control.name) },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )
        Row(
            horizontalArrangement = Arrangement.spacedBy(space = 4.dp),
            modifier = Modifier.horizontalScroll(state = rememberScrollState()),
        ) {
            control.hints.forEach { (label, value) ->
                TextButton(onClick = { control.value = value }) {
                    Text(text = if (control.value == value) "✓ $label" else label)
                }
            }
        }
    }
}

@Composable
private fun ToggleControl(control: PreviewControl.Toggle) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(
            text = control.name,
            modifier = Modifier.width(width = 120.dp),
        )
        Switch(
            checked = control.value,
            onCheckedChange = { control.value = it },
        )
    }
}
