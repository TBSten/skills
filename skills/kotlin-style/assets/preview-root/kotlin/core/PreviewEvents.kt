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
 * [event] for a callback that takes a value; the value is shown with the name.
 *
 * ## Example
 *
 * ```kotlin
 * onItemClick = valueEvent(name = "onItemClick"),
 * ```
 */
fun <T> PreviewRootScope.valueEvent(name: String): (T) -> Unit = { value -> logEvent(event = "$name($value)") }
