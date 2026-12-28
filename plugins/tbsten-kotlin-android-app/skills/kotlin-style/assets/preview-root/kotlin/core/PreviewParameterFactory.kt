import androidx.compose.runtime.Composable
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.SideEffect

/**
 * A kind of parameter, made by [PreviewRootScope.parameterFactory].
 * Call it to put a value of this kind on the control panel;
 * chain [nullable], [state], [dropdown], ... to change what the call gives or how the panel shows it.
 *
 * ## Example
 *
 * ```kotlin
 * MyTextField(
 *     label = stringParameter(default = "Name"),
 *     error = stringParameter.nullable(name = "error"),
 *     shape = shapeParameter.radio(),
 * )
 * ```
 */
open class PreviewParameterFactory<T> internal constructor(
    private val scope: PreviewRootScope,
    private val name: String,
    private val default: T,
    private val hints: List<Pair<String, T>>,
    private val choiceStyle: PreviewChoiceStyle,
    private val editor: @Composable (
        value: T,
        onValueChange: (T) -> Unit,
    ) -> Unit,
) {
    /**
     * The value picked in the panel; [default] until it is changed, and in a static preview.
     *
     * @param hints Named values (label to value) to pick in one tap: the ones that tend to break the layout.
     */
    @Composable
    operator fun invoke(
        default: T = this.default,
        name: String = this.name,
        hints: List<Pair<String, T>> = emptyList(),
    ): T {
        val control = control(
            default = default,
            name = name,
            hints = hints,
        )
        SideEffect { control.default = default }
        // 触られるまでは呼び出しごとの default を返す。テーマの色やラムダは再コンポーズで変わりうる
        return if (control.isDefault) default else control.value
    }

    /**
     * The same as calling the factory, but as a state, for a pair of `value` and `onValueChange`:
     * the previewed composable and the panel change the same value.
     *
     * ## Example
     *
     * ```kotlin
     * val query = stringParameter.state(name = "query")
     * SearchField(
     *     query = query.value,
     *     onQueryChange = { query.value = it },
     * )
     * ```
     */
    @Composable
    fun state(
        default: T = this.default,
        name: String = this.name,
        hints: List<Pair<String, T>> = emptyList(),
    ): MutableState<T> = control(
        default = default,
        name = name,
        hints = hints,
    )

    /** This kind with null added: the panel gets a "null" choice. Starts from null unless the call gives a default. */
    val nullable: PreviewParameterFactory<T?>
        get() = PreviewParameterFactory(
            scope = scope,
            name = name,
            default = null,
            hints = hints,
            choiceStyle = choiceStyle,
            editor = { value, onValueChange ->
                NullableEditor(
                    value = value,
                    fallback = default,
                    editor = editor,
                    onValueChange = onValueChange,
                )
            },
        )

    /** This kind with its hints side by side, however many they are. */
    val row: PreviewParameterFactory<T>
        get() = withChoiceStyle(choiceStyle = PreviewChoiceStyle.Row)

    /** This kind with its hints folded into the picked one, however few they are. */
    val dropdown: PreviewParameterFactory<T>
        get() = withChoiceStyle(choiceStyle = PreviewChoiceStyle.Dropdown)

    /** This kind with its hints one under another, all visible. */
    val radio: PreviewParameterFactory<T>
        get() = withChoiceStyle(choiceStyle = PreviewChoiceStyle.Radio)

    /**
     * This kind with another editor above its hints, for one preview that wants its own way of changing the value.
     *
     * ## Example
     *
     * ```kotlin
     * color = colorParameter.editor { value, onValueChange ->
     *     HexColorField(
     *         color = value,
     *         onColorChange = onValueChange,
     *     )
     * }(default = Color.Red),
     * ```
     */
    fun editor(
        editor: @Composable (
            value: T,
            onValueChange: (T) -> Unit,
        ) -> Unit,
    ): PreviewParameterFactory<T> = PreviewParameterFactory(
        scope = scope,
        name = name,
        default = default,
        hints = hints,
        choiceStyle = choiceStyle,
        editor = editor,
    )

    private fun withChoiceStyle(choiceStyle: PreviewChoiceStyle): PreviewParameterFactory<T> = PreviewParameterFactory(
        scope = scope,
        name = name,
        default = default,
        hints = hints,
        choiceStyle = choiceStyle,
        editor = editor,
    )

    @Composable
    private fun control(
        default: T,
        name: String,
        hints: List<Pair<String, T>>,
    ): PreviewControl<T> = scope.control(
        name = name,
        default = default,
        hints = hints + this.hints,
        choiceStyle = choiceStyle,
        editor = editor,
    )
}
