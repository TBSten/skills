import androidx.compose.runtime.Composable

/**
 * A control of [PreviewRoot] that is not an argument of the previewed composable:
 * it changes a CompositionLocal (density, layout direction, ...) around every preview.
 *
 * ## Example
 *
 * ```kotlin
 * internal object LayoutDirectionEnvironment : PreviewEnvironment {
 *     @Composable
 *     override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
 *         val layoutDirection = choiceParameter(
 *             default = LocalLayoutDirection.current,
 *             hints = listOf(
 *                 "Ltr" to LayoutDirection.Ltr,
 *                 "Rtl" to LayoutDirection.Rtl,
 *             ),
 *             name = "layoutDirection",
 *         )
 *         CompositionLocalProvider(
 *             LocalLayoutDirection provides layoutDirection,
 *             content = content,
 *         )
 *     }
 * }
 * ```
 */
interface PreviewEnvironment {
    /**
     * Registers its controls with a parameter (`choiceParameter`, `parameterFactory`), and calls [content] with the CompositionLocals provided.
     * Call [content] exactly once and at the same place for every value, or the preview loses its state.
     */
    @Composable
    fun PreviewRootScope.Provide(content: @Composable () -> Unit)
}

/** Nests [environments] around [content]; the first one becomes the outermost. */
@Composable
internal fun PreviewRootScope.ProvideEnvironments(
    environments: List<PreviewEnvironment>,
    content: @Composable () -> Unit,
) {
    val outermost = environments.firstOrNull()
    if (outermost == null) {
        content()
    } else {
        with(outermost) {
            Provide {
                ProvideEnvironments(
                    environments = environments.drop(n = 1),
                    content = content,
                )
            }
        }
    }
}
