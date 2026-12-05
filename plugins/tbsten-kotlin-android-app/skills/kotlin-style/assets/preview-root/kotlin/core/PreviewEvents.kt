/**
 * A callback that shows its calls in the panel instead of doing nothing.
 *
 * ## Example
 *
 * ```kotlin
 * onClick = event(name = "onClick"),
 * ```
 */
fun PreviewRootScope.event(name: String): () -> Unit = { logEvent(event = name) }

/**
 * [event] that also runs [onEvent] when it is called, e.g. to change a state of the preview.
 *
 * ## Example
 *
 * ```kotlin
 * onDismiss = event(name = "onDismiss") { visible = false },
 * ```
 */
fun PreviewRootScope.event(
    name: String,
    onEvent: () -> Unit,
): () -> Unit = {
    logEvent(event = name)
    onEvent()
}

/**
 * [event] for a callback that takes a value; the value is shown with the name.
 * The type of the value comes from the parameter it is passed to.
 *
 * ## Example
 *
 * ```kotlin
 * onItemClick = valueEvent(name = "onItemClick"),
 * ```
 */
fun <T> PreviewRootScope.valueEvent(name: String): (T) -> Unit = { value -> logEvent(event = "$name($value)") }

/**
 * [valueEvent] that also runs [onEvent] with the value.
 *
 * ## Example
 *
 * ```kotlin
 * onQueryChange = valueEvent(name = "onQueryChange") { query = it },
 * ```
 */
fun <T> PreviewRootScope.valueEvent(
    name: String,
    onEvent: (T) -> Unit,
): (T) -> Unit = { value ->
    logEvent(event = "$name($value)")
    onEvent(value)
}

/**
 * [valueEvent] for a callback that takes two values.
 *
 * ## Example
 *
 * ```kotlin
 * onMove = valueEvent2(name = "onMove"),
 * ```
 */
fun <A, B> PreviewRootScope.valueEvent2(name: String): (A, B) -> Unit = { first, second ->
    logEvent(event = "$name($first, $second)")
}

/**
 * [valueEvent2] that also runs [onEvent] with the values.
 *
 * ## Example
 *
 * ```kotlin
 * onMove = valueEvent2(name = "onMove") { from, to -> items = items.moved(from = from, to = to) },
 * ```
 */
fun <A, B> PreviewRootScope.valueEvent2(
    name: String,
    onEvent: (A, B) -> Unit,
): (A, B) -> Unit = { first, second ->
    logEvent(event = "$name($first, $second)")
    onEvent(
        first,
        second,
    )
}

/**
 * [valueEvent] for a callback that takes three values.
 *
 * ## Example
 *
 * ```kotlin
 * onResize = valueEvent3(name = "onResize"),
 * ```
 */
fun <A, B, C> PreviewRootScope.valueEvent3(name: String): (A, B, C) -> Unit = { first, second, third ->
    logEvent(event = "$name($first, $second, $third)")
}

/** [valueEvent3] that also runs [onEvent] with the values. */
fun <A, B, C> PreviewRootScope.valueEvent3(
    name: String,
    onEvent: (A, B, C) -> Unit,
): (A, B, C) -> Unit = { first, second, third ->
    logEvent(event = "$name($first, $second, $third)")
    onEvent(
        first,
        second,
        third,
    )
}
