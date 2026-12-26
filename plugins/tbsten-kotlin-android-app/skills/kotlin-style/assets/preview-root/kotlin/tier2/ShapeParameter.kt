import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.CutCornerShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.unit.dp

/**
 * A shape picked in interactive preview: rectangle, rounded, cut or circle.
 *
 * ## Example
 *
 * ```kotlin
 * shape = shapeParameter(default = MaterialTheme.shapes.medium),
 * ```
 */
val PreviewRootScope.shapeParameter: PreviewParameterFactory<Shape>
    get() = parameterFactory(
        name = "shape",
        default = RectangleShape,
        hints = ShapeHints,
    )

private val ShapeHints: List<Pair<String, Shape>> = listOf(
    "Rectangle" to RectangleShape,
    "Rounded 4" to RoundedCornerShape(size = 4.dp),
    "Rounded 16" to RoundedCornerShape(size = 16.dp),
    "Rounded 28" to RoundedCornerShape(size = 28.dp),
    "Cut 8" to CutCornerShape(size = 8.dp),
    "Circle" to CircleShape,
)
