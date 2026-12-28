import androidx.compose.foundation.layout.Arrangement
import androidx.compose.ui.unit.dp

/**
 * An `Arrangement.Horizontal` picked in interactive preview (the `horizontalArrangement` of a `Row`).
 *
 * ## Example
 *
 * ```kotlin
 * horizontalArrangement = horizontalArrangementParameter(default = Arrangement.SpaceBetween),
 * ```
 */
val PreviewRootScope.horizontalArrangementParameter: PreviewParameterFactory<Arrangement.Horizontal>
    get() = parameterFactory(
        name = "horizontalArrangement",
        default = Arrangement.Start,
        hints = listOf(
            "Start" to Arrangement.Start,
            "Center" to Arrangement.Center,
            "End" to Arrangement.End,
            "SpaceBetween" to Arrangement.SpaceBetween,
            "SpaceAround" to Arrangement.SpaceAround,
            "SpaceEvenly" to Arrangement.SpaceEvenly,
            "spacedBy 8" to Arrangement.spacedBy(space = 8.dp),
        ),
    )

/** An `Arrangement.Vertical` picked in interactive preview (the `verticalArrangement` of a `Column`). */
val PreviewRootScope.verticalArrangementParameter: PreviewParameterFactory<Arrangement.Vertical>
    get() = parameterFactory(
        name = "verticalArrangement",
        default = Arrangement.Top,
        hints = listOf(
            "Top" to Arrangement.Top,
            "Center" to Arrangement.Center,
            "Bottom" to Arrangement.Bottom,
            "SpaceBetween" to Arrangement.SpaceBetween,
            "SpaceAround" to Arrangement.SpaceAround,
            "SpaceEvenly" to Arrangement.SpaceEvenly,
            "spacedBy 8" to Arrangement.spacedBy(space = 8.dp),
        ),
    )
