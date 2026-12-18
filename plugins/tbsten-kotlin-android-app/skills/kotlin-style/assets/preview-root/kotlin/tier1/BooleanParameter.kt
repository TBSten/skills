/**
 * A flag switched in interactive preview. On by default: most flags are named after the usual case (`enabled`, `visible`).
 *
 * ## Example
 *
 * ```kotlin
 * enabled = booleanParameter(name = "enabled"),
 * ```
 */
val PreviewRootScope.booleanParameter: PreviewParameterFactory<Boolean>
    get() = parameterFactory(
        name = "flag",
        default = true,
    ) { value, onValueChange ->
        PreviewSwitchEditor(
            checked = value,
            onCheckedChange = onValueChange,
        )
    }
