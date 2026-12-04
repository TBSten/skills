package com.example.ui.preview

import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.remember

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
                hints = hints.toMap(),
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
