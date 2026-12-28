// 配置先: :domain:model:testing の main source set (KMP なら commonMain)
package com.example.domain.model.testing // TODO: package

import io.kotest.property.Arb
import io.kotest.property.arbitrary.withEdgecases

/**
 * Creates the property-based-testing generator ([Arb]) of one domain model.
 *
 * Implement it on the same object as [Samples] and get the generator with [arb].
 *
 * ## Example
 *
 * ```kotlin
 * object ItemSamples : Samples<Item>(), ArbFactory<Item> {
 *     override fun arbFactory(): Arb<Item> = arbitrary {
 *         Item(
 *             id = ItemIdSamples.arb().bind(),
 *             name = Arb.string().bind(),
 *         )
 *     }
 * }
 * ```
 */
interface ArbFactory<T> {
    /**
     * Builds the generator. Call [arb] instead of this, which also adds the representatives as edge cases.
     */
    fun arbFactory(): Arb<T>
}

/**
 * The generator of the model. The representative values of [Samples] are added as edge cases,
 * so property tests also try `basic`, `emptyName` and the other named values.
 *
 * ## Example
 *
 * ```kotlin
 * checkAll(ItemSamples.arb()) { item -> ... }
 * ```
 */
fun <T, F> F.arb(): Arb<T> where F : Samples<T>, F : ArbFactory<T> =
    arbFactory().withEdgecases(edgecases = representatives.map { it.value })
