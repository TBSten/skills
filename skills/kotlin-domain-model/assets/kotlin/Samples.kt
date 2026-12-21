// 配置先: :domain:model:testing の main source set (KMP なら commonMain)
package com.example.domain.model.testing // TODO: package

import kotlin.properties.PropertyDelegateProvider
import kotlin.properties.ReadOnlyProperty

/**
 * Named representative values of one domain model, shared by tests and Compose Previews.
 *
 * Declare each value with `by representative { ... }`. The property name becomes the name of the value,
 * and [representatives] lists them in declaration order.
 * Values are created lazily, so a representative can be built from another one with `copy`.
 *
 * ## Example
 *
 * ```kotlin
 * object ItemSamples : Samples<Item>(), ArbFactory<Item> {
 *     val basic by representative {
 *         Item(
 *             id = ItemIdSamples.basic,
 *             name = "Sample 1",
 *         )
 *     }
 *     val emptyName by representative { basic.copy(name = "") }
 *
 *     override fun arbFactory(): Arb<Item> = arbitrary { ... }
 * }
 * ```
 */
abstract class Samples<T> {
    private val entries = mutableListOf<Entry<T>>()

    /**
     * Every representative value with its property name, in declaration order.
     *
     * ## Example
     *
     * ```kotlin
     * ItemSamples.representatives.forEach { println("${it.name}: ${it.value}") }
     * ```
     */
    val representatives: List<Representative<T>>
        get() = entries.map { entry ->
            Representative(
                name = entry.name,
                value = entry.value.value,
            )
        }

    /**
     * Declares a representative value. Use it as a property delegate: `val basic by representative { ... }`.
     *
     * ## Example
     *
     * ```kotlin
     * val basic by representative { Item(id = ItemIdSamples.basic, name = "Sample 1") }
     * ```
     *
     * @param create builds the value. It runs once, the first time the value is read.
     */
    protected fun representative(create: () -> T): PropertyDelegateProvider<Samples<T>, ReadOnlyProperty<Samples<T>, T>> =
        PropertyDelegateProvider { _, property ->
            val value = lazy(create)
            entries += Entry(
                name = property.name,
                value = value,
            )
            ReadOnlyProperty { _, _ -> value.value }
        }

    private class Entry<T>(
        val name: String,
        val value: Lazy<T>,
    )
}

/**
 * One value of [Samples.representatives].
 *
 * ## Example
 *
 * ```kotlin
 * val basic: Representative<Item> = ItemSamples.representatives.first()
 * basic.name // "basic"
 * ```
 *
 * @property name the property name the value was declared with.
 * @property value the value.
 */
data class Representative<out T>(
    val name: String,
    val value: T,
)
