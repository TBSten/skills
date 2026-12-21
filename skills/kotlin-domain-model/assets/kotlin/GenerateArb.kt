// 配置先: :domain:model:testing の main source set (KMP なら commonMain)。KSP を使うときだけ置く
package com.example.domain.model.testing // TODO: package

import kotlin.reflect.KClass

/**
 * Generates the [io.kotest.property.Arb] factories of [types] as extension functions of the annotated object.
 *
 * The KSP processor placed by the kotlin-domain-model skill writes `fun ItemSamples.itemArb(id: Arb<ItemId> = ..., name: Arb<String> = ...)`
 * for each type, and for the domain models its constructor uses. A parameter whose type has its own `{Type}Samples`
 * defaults to `{Type}Samples.arb()`, so its representatives are tried as edge cases.
 * A parameter the processor cannot build an Arb for (an unknown type, or a type that refers back to the model) has no default.
 *
 * ## Example
 *
 * ```kotlin
 * @GenerateArb(Item::class)
 * object ItemSamples : Samples<Item>(), ArbFactory<Item> {
 *     val basic by representative { ... }
 *
 *     override fun arbFactory(): Arb<Item> = itemArb()
 * }
 * ```
 *
 * @property types the domain models to generate the Arb factories of.
 */
@Target(AnnotationTarget.CLASS)
@Retention(AnnotationRetention.SOURCE)
annotation class GenerateArb(vararg val types: KClass<*>)
