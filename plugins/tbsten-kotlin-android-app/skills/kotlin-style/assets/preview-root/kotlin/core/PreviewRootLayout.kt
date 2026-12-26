import androidx.compose.runtime.Composable
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.layout.Placeable
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.constrainHeight
import androidx.compose.ui.unit.constrainWidth

/**
 * Puts [panel] under [content] without letting the content push the panel out.
 *
 * ```txt
 * bounded height              unbounded height (inside a scroll)
 * ┌──────────────┐            ┌──────────────┐
 * │ content      │ the rest   │ content      │ as tall as it wants
 * ├──────────────┤            ├──────────────┤
 * │ panel        │ its own    │ panel        │ its own
 * └──────────────┘            └──────────────┘
 * ```
 */
@Composable
internal fun PreviewRootLayout(
    content: @Composable () -> Unit,
    panel: @Composable () -> Unit,
) {
    Layout(
        contents = listOf(
            content,
            panel,
        ),
    ) { (contentMeasurables, panelMeasurables), constraints ->
        val loose = constraints.copy(
            minWidth = 0,
            minHeight = 0,
        )
        // パネルを先に測る。中身が fillMaxSize や LazyColumn でも、パネルの高さは必ず残る
        val panelPlaceables = panelMeasurables.map { it.measure(loose) }
        val panelHeight = panelPlaceables.sumOf { it.height }
        val contentPlaceables = contentMeasurables.map { it.measure(loose.leavingHeight(height = panelHeight)) }
        val contentHeight = contentPlaceables.maxOfOrNull { it.height } ?: 0
        val height = constraints.constrainHeight(height = contentHeight + panelHeight)
        layout(
            width = constraints.constrainWidth(width = (contentPlaceables + panelPlaceables).maxOfOrNull { it.width } ?: 0),
            height = height,
        ) {
            placeColumn(
                placeables = contentPlaceables.take(n = 1),
                top = 0,
            )
            placeColumn(
                placeables = panelPlaceables,
                top = height - panelHeight,
            )
        }
    }
}

/** The constraints of the content once [height] is taken by the panel. */
private fun Constraints.leavingHeight(height: Int): Constraints = if (hasBoundedHeight) {
    copy(maxHeight = (maxHeight - height).coerceAtLeast(minimumValue = 0))
} else {
    // スクロールの中など高さに上限が無いとき。中身は PreviewRoot が無いときと同じ高さになる
    this
}

private fun Placeable.PlacementScope.placeColumn(
    placeables: List<Placeable>,
    top: Int,
) {
    var y = top
    placeables.forEach { placeable ->
        placeable.place(
            x = 0,
            y = y,
        )
        y += placeable.height
    }
}
