import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

/**
 * A slot (`@Composable () -> Unit`) swapped in interactive preview:
 * the content the preview gives as `default`, or a stand-in that is empty, long or large.
 * For a slot with a receiver, call the result inside it: `actions = { actions() }`.
 *
 * ## Example
 *
 * ```kotlin
 * icon = slotParameter(
 *     default = { Icon(imageVector = Icons.Default.Add, contentDescription = null) },
 *     name = "icon",
 * ),
 * trailing = slotParameter.nullable(name = "trailing"),
 * ```
 */
val PreviewRootScope.slotParameter: PreviewParameterFactory<@Composable () -> Unit>
    get() = parameterFactory(
        name = "content",
        default = EmptySlot,
        hints = SlotHints,
    )

private val EmptySlot: @Composable () -> Unit = { /* 空の slot。何も出さないときの崩れを見る */ }

private val SlotHints: List<Pair<String, @Composable () -> Unit>> = listOf(
    "Empty" to EmptySlot,
    "Text" to { BasicText(text = "Slot") },
    "Long text" to { BasicText(text = "Slot content that is long enough to wrap. ".repeat(n = 6)) },
    "Small box" to { SlotBox(size = 24) },
    "Large box" to { SlotBox(size = 240) },
)

@Composable
private fun SlotBox(size: Int) {
    Box(
        modifier = Modifier
            .size(size = size.dp)
            .background(color = Color.Gray),
    )
}
