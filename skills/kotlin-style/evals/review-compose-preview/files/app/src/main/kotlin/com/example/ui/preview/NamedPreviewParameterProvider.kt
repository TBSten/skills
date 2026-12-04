package com.example.ui.preview

import androidx.compose.ui.tooling.preview.PreviewParameterProvider

abstract class NamedPreviewParameterProvider<T>(
    private vararg val namesAndValues: Pair<String, T>,
    private val keepOrder: Boolean = true,
) : PreviewParameterProvider<T> {

    constructor(
        builder: MutableList<Pair<String, T>>.() -> Unit,
        keepOrder: Boolean = true,
    ) : this(
        *buildList(builder).toTypedArray(),
        keepOrder = keepOrder,
    )

    private val digits = namesAndValues.size.toString().length

    override val values: Sequence<T>
        get() = namesAndValues
            .map { it.second }
            .asSequence()

    override fun getDisplayName(index: Int): String =
        buildString {
            if (keepOrder) {
                append(
                    (index + 1).toString().padStart(
                        length = digits,
                        padChar = '0',
                    ),
                )
                append(": ")
            }
            append(namesAndValues[index].first)
        }
}

abstract class EnumPreviewParameterProvider<T : Enum<T>>(
    entries: List<T>,
    keepOrder: Boolean = true,
) : NamedPreviewParameterProvider<T>(
    namesAndValues = entries.map { it.name to it }.toTypedArray(),
    keepOrder = keepOrder,
)
