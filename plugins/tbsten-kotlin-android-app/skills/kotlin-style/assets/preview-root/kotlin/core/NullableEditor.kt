import androidx.compose.foundation.layout.Column
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue

/** The editor of [PreviewParameterFactory.nullable]: null or not, then [editor] for the value. */
@Composable
internal fun <T> NullableEditor(
    value: T?,
    fallback: T,
    editor: @Composable (
        value: T,
        onValueChange: (T) -> Unit,
    ) -> Unit,
    onValueChange: (T?) -> Unit,
) {
    // null にしても editor に出す値が要る。null から戻したときに直前の値へ戻れるようにもなる
    var lastNonNull by remember { mutableStateOf(fallback) }
    SideEffect {
        if (value != null) lastNonNull = value
    }
    Column {
        PreviewChoiceEditor(
            choices = listOf(
                "null" to true,
                "not null" to false,
            ),
            selected = value == null,
            onSelect = { isNull -> onValueChange(if (isNull) null else lastNonNull) },
        )
        editor(
            value ?: lastNonNull,
            onValueChange,
        )
    }
}
