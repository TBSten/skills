package com.example.ui.preview

import com.example.ui.theme.AppTheme
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/**
 * Wraps every preview: applies the app theme and gives [PreviewRootScope],
 * whose parameters and events can be changed and seen in interactive preview.
 */
@Composable
fun PreviewRoot(
    content: @Composable PreviewRootScope.() -> Unit,
) {
    val scope = remember { PreviewRootScope() }
    AppTheme {
        Surface {
            Column {
                Box {
                    scope.content()
                }
                PreviewControlPanel(scope = scope)
            }
        }
    }
}

@Stable
class PreviewRootScope internal constructor() {
    internal val controls = mutableStateListOf<PreviewControl>()
    internal val events = mutableStateListOf<String>()

    /** A text that can be typed or picked from [hints] (label to value) in interactive preview. */
    @Composable
    fun stringParameter(
        default: String,
        hints: List<Pair<String, String>> = emptyList(),
        name: String = "text",
    ): String {
        val control = remember {
            PreviewControl.Text(
                name = name,
                default = default,
                hints = hints,
            )
        }
        Register(control = control)
        return control.value
    }

    /** A flag that can be switched in interactive preview. */
    @Composable
    fun booleanParameter(
        name: String,
        default: Boolean = true,
    ): Boolean {
        val control = remember {
            PreviewControl.Toggle(
                name = name,
                default = default,
            )
        }
        Register(control = control)
        return control.value
    }

    /** A callback that shows its calls in the panel instead of doing nothing. */
    fun event(name: String): () -> Unit = { events += name }

    /** [event] for a callback that takes a value; the value is shown with the name. */
    fun <T> valueEvent(name: String): (T) -> Unit = { value -> events += "$name($value)" }

    @Composable
    private fun Register(control: PreviewControl) {
        DisposableEffect(control) {
            controls += control
            onDispose { controls -= control }
        }
    }
}

internal sealed interface PreviewControl {
    val name: String

    class Text(
        override val name: String,
        default: String,
        val hints: List<Pair<String, String>>,
    ) : PreviewControl {
        var value by mutableStateOf(default)
    }

    class Toggle(
        override val name: String,
        default: Boolean,
    ) : PreviewControl {
        var value by mutableStateOf(default)
    }
}

@Composable
private fun PreviewControlPanel(scope: PreviewRootScope) {
    if (scope.controls.isEmpty() && scope.events.isEmpty()) return
    var expanded by remember { mutableStateOf(false) }
    Column(modifier = Modifier.fillMaxWidth()) {
        Text(
            text = buildString {
                append(if (expanded) "▼ " else "▶ ")
                append("Preview controls")
                scope.events.lastOrNull()?.let { last ->
                    append(" · ")
                    append(last)
                    append(" ×")
                    append(scope.events.count { it == last })
                }
            },
            style = MaterialTheme.typography.labelMedium,
            modifier = Modifier
                .fillMaxWidth()
                .clickable { expanded = !expanded }
                .padding(all = 8.dp),
        )
        if (expanded) {
            Column(
                verticalArrangement = Arrangement.spacedBy(space = 8.dp),
                modifier = Modifier.padding(all = 8.dp),
            ) {
                scope.controls.forEach { control ->
                    ControlRow(control = control)
                }
                scope.events.takeLast(n = 5).asReversed().forEach { event ->
                    Text(
                        text = event,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }
        }
    }
}

@Composable
private fun ControlRow(control: PreviewControl) {
    when (control) {
        is PreviewControl.Text -> Column {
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

        is PreviewControl.Toggle -> Row(verticalAlignment = Alignment.CenterVertically) {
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
}
