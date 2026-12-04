import androidx.compose.ui.tooling.preview.PreviewParameterProvider

/**
 * Adds every value of [provider] with its name, to put several providers into one.
 * For the `builder` of [NamedPreviewParameterProvider].
 *
 * ## Example
 *
 * ```kotlin
 * class AllCardStateProvider : NamedPreviewParameterProvider<CardState>(
 *     builder = {
 *         addAll(provider = NormalCardStateProvider())
 *         addAll(provider = ErrorCardStateProvider())
 *         add("空" to CardState.Empty)
 *     },
 * )
 * ```
 */
fun <T> MutableList<Pair<String, T>>.addAll(provider: PreviewParameterProvider<out T>) {
    addAll(elements = provider.namedValues())
}

/**
 * Adds every combination of the values of two providers, because a preview takes only one `@PreviewParameter`.
 * The name of each combination is the two names joined with " × ".
 *
 * ## Example
 *
 * ```kotlin
 * class ButtonStateProvider : NamedPreviewParameterProvider<ButtonState>(
 *     builder = {
 *         addCombinations(
 *             first = ButtonSizeProvider(),
 *             second = EnabledProvider(),
 *         ) { size, enabled ->
 *             ButtonState(
 *                 size = size,
 *                 enabled = enabled,
 *             )
 *         }
 *     },
 * )
 * ```
 */
fun <A, B, T> MutableList<Pair<String, T>>.addCombinations(
    first: PreviewParameterProvider<A>,
    second: PreviewParameterProvider<B>,
    combine: (A, B) -> T,
) {
    val secondValues = second.namedValues()
    first.namedValues().forEach { (firstName, firstValue) ->
        secondValues.forEach { (secondName, secondValue) ->
            add(
                combinationName(
                    firstName,
                    secondName,
                ) to combine(
                    firstValue,
                    secondValue,
                ),
            )
        }
    }
}

/** [addCombinations] of three providers. */
fun <A, B, C, T> MutableList<Pair<String, T>>.addCombinations(
    first: PreviewParameterProvider<A>,
    second: PreviewParameterProvider<B>,
    third: PreviewParameterProvider<C>,
    combine: (A, B, C) -> T,
) {
    val secondValues = second.namedValues()
    val thirdValues = third.namedValues()
    first.namedValues().forEach { (firstName, firstValue) ->
        secondValues.forEach { (secondName, secondValue) ->
            thirdValues.forEach { (thirdName, thirdValue) ->
                add(
                    combinationName(
                        firstName,
                        secondName,
                        thirdName,
                    ) to combine(
                        firstValue,
                        secondValue,
                        thirdValue,
                    ),
                )
            }
        }
    }
}

private fun combinationName(vararg names: String): String = names.joinToString(separator = " × ")
