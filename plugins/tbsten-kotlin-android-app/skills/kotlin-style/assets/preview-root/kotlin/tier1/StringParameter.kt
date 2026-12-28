/**
 * A text typed in interactive preview.
 * Every text offers "Empty", "Long" and "Multiline"; add the values of your own that tend to break the layout to `hints`.
 *
 * ## Example
 *
 * ```kotlin
 * text = stringParameter(
 *     default = "Click me",
 *     hints = listOf("Emoji" to "🎉🎉🎉"),
 * ),
 * ```
 */
val PreviewRootScope.stringParameter: PreviewParameterFactory<String>
    get() = parameterFactory(
        name = "text",
        default = "",
        hints = StringHints,
    ) { value, onValueChange ->
        PreviewTextEditor(
            value = value,
            onValueChange = onValueChange,
        )
    }

private val StringHints = listOf(
    "Empty" to "",
    "Long" to "The quick brown fox jumps over the lazy dog. ".repeat(n = 8).trim(),
    "Multiline" to "Line 1\nLine 2\nLine 3",
)
