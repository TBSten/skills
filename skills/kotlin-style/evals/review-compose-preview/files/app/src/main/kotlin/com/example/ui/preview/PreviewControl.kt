package com.example.ui.preview

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** A value in [PreviewRootScope] that the control panel can change. */
internal sealed interface PreviewControl {
    val name: String

    class Text(
        override val name: String,
        default: String,
        val hints: Map<String, String>,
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
