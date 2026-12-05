package com.example.ui.button

import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.tooling.preview.PreviewParameter
import androidx.compose.ui.tooling.preview.PreviewParameterProvider
import androidx.compose.ui.tooling.preview.datasource.CollectionPreviewParameterProvider
import com.example.ui.preview.PreviewRoot
import com.example.ui.theme.AppTheme

enum class ButtonSize {
    Small,
    Medium,
    Large,
}

@Composable
fun MyButton(
    text: String,
    enabled: Boolean,
    size: ButtonSize,
    onClick: () -> Unit,
) {
    Button(
        onClick = onClick,
        enabled = enabled,
    ) {
        Text(text = text)
    }
}

class ButtonTextProvider : PreviewParameterProvider<String> {
    override val values = sequenceOf(
        "Click me",
        "",
        "abcdefghijklmnopqrstuvwxyz".repeat(10),
    )
}

class ButtonSizeProvider : CollectionPreviewParameterProvider<ButtonSize>(ButtonSize.entries)

@Preview
@Composable
private fun MyButtonPreview() {
    AppTheme {
        MyButton(
            text = "Click me",
            enabled = true,
            size = ButtonSize.Medium,
            onClick = {},
        )
    }
}

@Preview
@Composable
private fun MyButtonTextPreview(
    @PreviewParameter(ButtonTextProvider::class) text: String,
) = PreviewRoot {
    MyButton(
        text = text,
        enabled = booleanParameter(name = "enabled"),
        size = ButtonSize.Medium,
        onClick = event(name = "onClick"),
    )
}

@Preview
@Composable
private fun MyButtonSizePreview(
    @PreviewParameter(ButtonSizeProvider::class) size: ButtonSize,
) = PreviewRoot {
    MyButton(
        text = stringParameter(default = "Click me"),
        enabled = true,
        size = size,
        onClick = event(name = "onClick"),
    )
}
