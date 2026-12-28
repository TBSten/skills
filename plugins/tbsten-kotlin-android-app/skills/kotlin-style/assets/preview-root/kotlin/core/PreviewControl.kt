import androidx.compose.foundation.layout.Column
import androidx.compose.runtime.Composable
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** A value registered by a [PreviewParameterFactory], with what the panel shows for it. */
internal class PreviewControl<T>(
    val name: String,
    default: T,
    hints: List<Pair<String, T>>,
    choiceStyle: PreviewChoiceStyle,
    editor: @Composable (
        value: T,
        onValueChange: (T) -> Unit,
    ) -> Unit,
) : MutableState<T> {
    var default by mutableStateOf(default)
    var hints by mutableStateOf(hints)
    var choiceStyle by mutableStateOf(choiceStyle)
    var editor by mutableStateOf(editor)

    /** True until the value is changed from the panel or the previewed composable. */
    var isDefault by mutableStateOf(true)
        private set

    private var changed by mutableStateOf(default)

    override var value: T
        get() = if (isDefault) default else changed
        set(value) {
            changed = value
            isDefault = false
        }

    override fun component1(): T = value

    override fun component2(): (T) -> Unit = { value = it }

    fun reset() {
        isDefault = true
    }

    @Composable
    fun Editor() {
        Column {
            editor(value) { value = it }
            if (hints.isNotEmpty()) {
                HintEditor()
            }
        }
    }

    @Composable
    private fun HintEditor() {
        val labels = hints.map { it.first }
        // default と同じ値の hint があれば、それが「既定」を兼ねる (enum など)。無ければ Default を足して戻れるようにする
        val defaultLabel = hints.firstOrNull { it.second == default }?.first ?: DefaultLabel
        PreviewChoiceEditor(
            choices = (if (defaultLabel == DefaultLabel) listOf(DefaultLabel) + labels else labels).map { it to it },
            selected = if (isDefault) defaultLabel else hints.firstOrNull { it.second == value }?.first,
            onSelect = { label ->
                val hint = hints.firstOrNull { it.first == label }
                if (hint == null) reset() else value = hint.second
            },
            style = choiceStyle,
        )
    }
}

private const val DefaultLabel = "Default"
