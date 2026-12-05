import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.painter.Painter

/**
 * A `Painter` swapped in interactive preview: the image the preview gives as `default`,
 * or a stand-in with another aspect ratio, to see how an image is scaled and cropped.
 *
 * ## Example
 *
 * ```kotlin
 * painter = painterParameter(default = painterResource(id = R.drawable.sample)),
 * ```
 */
val PreviewRootScope.painterParameter: PreviewParameterFactory<Painter>
    get() = parameterFactory(
        name = "painter",
        default = SquarePainter,
        hints = PainterHints,
    )

private val SquarePainter: Painter = StandInPainter(
    width = 200f,
    height = 200f,
)

private val PainterHints: List<Pair<String, Painter>> = listOf(
    "Square" to SquarePainter,
    "Wide 16:9" to StandInPainter(
        width = 320f,
        height = 180f,
    ),
    "Tall 9:16" to StandInPainter(
        width = 180f,
        height = 320f,
    ),
    "Tiny" to StandInPainter(
        width = 16f,
        height = 16f,
    ),
)

/** A gray image with its diagonals drawn, so cropping and stretching can be seen. */
private class StandInPainter(
    width: Float,
    height: Float,
) : Painter() {
    override val intrinsicSize = Size(
        width = width,
        height = height,
    )

    override fun DrawScope.onDraw() {
        drawRect(color = Color.LightGray)
        drawLine(
            color = Color.DarkGray,
            start = Offset.Zero,
            end = Offset(
                x = size.width,
                y = size.height,
            ),
        )
        drawLine(
            color = Color.DarkGray,
            start = Offset(
                x = size.width,
                y = 0f,
            ),
            end = Offset(
                x = 0f,
                y = size.height,
            ),
        )
    }
}
