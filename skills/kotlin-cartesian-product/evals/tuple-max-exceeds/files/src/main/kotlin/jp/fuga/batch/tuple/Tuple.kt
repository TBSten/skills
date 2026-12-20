/**
 * Type-safe Tuple data classes for Kotlin.
 *
 * Provides [Tuple0] through [Tuple5] for grouping multiple values with distinct types.
 * [Tuple2] and [Tuple3] are typealiases for [Pair] and [Triple] respectively.
 *
 * @see tupleOf Factory functions to create Tuple instances.
 */
package jp.fuga.batch.tuple

/**
 * A tuple with zero elements.
 */
data object Tuple0 {
    override fun toString(): String = "()"
}

/**
 * A tuple with one element.
 */
data class Tuple1<A0>(
    val first: A0,
) {
    override fun toString(): String = "($first)"
}

/**
 * A tuple with two elements. Typealias for [Pair].
 */
typealias Tuple2<A0, A1> = Pair<A0, A1>

/**
 * A tuple with three elements. Typealias for [Triple].
 */
typealias Tuple3<A0, A1, A2> = Triple<A0, A1, A2>

/**
 * A tuple with four elements.
 */
data class Tuple4<A0, A1, A2, A3>(
    val first: A0,
    val second: A1,
    val third: A2,
    val fourth: A3,
) {
    override fun toString(): String = "($first, $second, $third, $fourth)"
}

/**
 * A tuple with five elements.
 */
data class Tuple5<A0, A1, A2, A3, A4>(
    val first: A0,
    val second: A1,
    val third: A2,
    val fourth: A3,
    val fifth: A4,
) {
    override fun toString(): String = "($first, $second, $third, $fourth, $fifth)"
}
