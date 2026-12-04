package com.example.ui.preview

import com.example.ui.theme.AppTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember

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
