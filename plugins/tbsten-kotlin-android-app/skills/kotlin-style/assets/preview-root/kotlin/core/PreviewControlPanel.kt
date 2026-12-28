import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp

/**
 * The panel under a preview. Folded by default so a static preview only shows one line;
 * in interactive preview, tap it to change the parameters and see the latest events.
 */
@Composable
internal fun PreviewControlPanel(state: PreviewRootState) {
    val controls = state.scope.controls
    val environmentControls = state.environmentScope.controls
    // 操作するものが無い Preview には、パネルごと出さない
    if (controls.isEmpty() && environmentControls.isEmpty() && state.events.isEmpty()) return
    var expanded by remember { mutableStateOf(false) }
    PanelSurface(modifier = Modifier.fillMaxWidth()) {
        Column {
            FoldHeader(
                title = "Preview controls",
                expanded = expanded,
                events = state.events,
                onClick = { expanded = !expanded },
            )
            if (expanded) {
                PanelBody(
                    state = state,
                    controls = controls,
                    environmentControls = environmentControls,
                )
            }
        }
    }
}

@Composable
private fun PanelBody(
    state: PreviewRootState,
    controls: List<PreviewControl<*>>,
    environmentControls: List<PreviewControl<*>>,
) {
    Column(
        verticalArrangement = Arrangement.spacedBy(space = 8.dp),
        // 開いたパネルが Preview を覆い尽くさないよう、高さに上限を付けてスクロールさせる
        modifier = Modifier
            .heightIn(max = 280.dp)
            .verticalScroll(state = rememberScrollState())
            .padding(horizontal = 8.dp),
    ) {
        ControlList(controls = controls)
        if (environmentControls.isNotEmpty()) {
            EnvironmentSection(controls = environmentControls)
        }
        state.events.takeLast(n = 5).asReversed().forEach { event ->
            PanelCaption(text = event)
        }
        PanelTextButton(
            text = "Reset",
            onClick = state::reset,
        )
    }
}

/** The environments are the same in every preview, so they stay folded until they are wanted. */
@Composable
private fun EnvironmentSection(controls: List<PreviewControl<*>>) {
    var expanded by remember { mutableStateOf(false) }
    Column {
        FoldHeader(
            title = "Environment",
            expanded = expanded,
            events = emptyList(),
            onClick = { expanded = !expanded },
        )
        if (expanded) {
            ControlList(controls = controls)
        }
    }
}

@Composable
private fun ControlList(controls: List<PreviewControl<*>>) {
    Column(verticalArrangement = Arrangement.spacedBy(space = 8.dp)) {
        controls.forEach { control ->
            // UI テストから「この名前のパラメータの editor」を探せるようにする
            Column(modifier = Modifier.testTag(tag = "PreviewControl:${control.name}")) {
                PanelCaption(text = control.name)
                control.Editor()
            }
        }
    }
}

@Composable
private fun FoldHeader(
    title: String,
    expanded: Boolean,
    events: List<String>,
    onClick: () -> Unit,
) {
    PanelText(
        text = buildString {
            append(if (expanded) "▼ " else "▶ ")
            append(title)
            events.lastOrNull()?.let { last ->
                append(" · ")
                append(last)
                append(" ×")
                append(events.count { it == last })
            }
        },
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(all = 8.dp),
    )
}
