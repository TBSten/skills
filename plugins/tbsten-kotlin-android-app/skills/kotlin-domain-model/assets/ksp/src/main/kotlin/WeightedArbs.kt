// 配置先: KSP processor モジュール (例: :domain:model:testing:processor) の src/main/kotlin
package com.example.domain.model.testing.processor // TODO: package

import com.squareup.kotlinpoet.CodeBlock
import com.squareup.kotlinpoet.FunSpec
import com.squareup.kotlinpoet.ParameterSpec
import com.squareup.kotlinpoet.joinToCode

/**
 * Adds an `xxxWeight: Int = 1` parameter per choice and returns `Arb.choose(xxxWeight to arb, ...)`.
 * Each choice is picked with the probability weight / (sum of the weights).
 */
internal fun FunSpec.Builder.weighted(choices: List<WeightedChoice>): FunSpec {
    choices.forEach { choice ->
        addParameter(
            parameterSpec = ParameterSpec.builder(
                name = choice.weight,
                type = Int::class,
            )
                .defaultValue(format = "1")
                .build(),
        )
    }
    val pairs = choices.map { choice ->
        CodeBlock.of(
            "%N to %L,\n",
            choice.weight,
            choice.arb,
        )
    }
    return addKdoc(format = "Each one is picked with the probability `xxxWeight / (sum of the weights)`. Pass 0 to leave one out.\n")
        .addCode(
            format = "return %T.%M(\n",
            ArbClass,
            Choose,
        )
        .addCode(
            pairs.joinToCode(
                separator = "",
                prefix = "⇥",
                suffix = "⇤",
            ),
        )
        .addCode(format = ")\n")
        .build()
}

/** One choice of `Arb.choose`: the name of its weight parameter and its Arb. */
internal class WeightedChoice(
    val weight: String,
    val arb: CodeBlock,
)

/** `Food` -> `foodWeight`, `DAILY_GOODS` -> `dailyGoodsWeight`, `onSale` -> `onSaleWeight`. */
internal fun weightName(name: String): String {
    val camel = when {
        name.any(Char::isLowerCase) -> name.replaceFirstChar { it.lowercase() }
        else -> name.lowercase()
            .split("_")
            .filter(String::isNotEmpty)
            .mapIndexed { index, part -> if (index == 0) part else part.replaceFirstChar { it.uppercase() } }
            .joinToString(separator = "")
    }
    return camel + "Weight"
}
