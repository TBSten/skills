import com.example.util.cartesianProduct
import kotlin.test.Test
import kotlin.test.assertEquals

class CartesianProductTest {
    @Test
    fun sequenceWithTransformKeepsLexicographicOrder() {
        val result = cartesianProduct(sequenceOf(1, 2), sequenceOf("a", "b")) { n, s -> "$n$s" }
        assertEquals(listOf("1a", "1b", "2a", "2b"), result.toList())
    }

    @Test
    fun sequenceReturnsPairAndTriple() {
        assertEquals(
            listOf(1 to 'x', 2 to 'x'),
            cartesianProduct(sequenceOf(1, 2), sequenceOf('x')).toList(),
        )
        assertEquals(
            listOf(Triple(1, true, "a"), Triple(1, false, "a")),
            cartesianProduct(sequenceOf(1), sequenceOf(true, false), sequenceOf("a")).toList(),
        )
    }

    @Test
    fun sequenceIsLazyEvenWhenTheFirstIsInfinite() {
        val result = cartesianProduct(generateSequence(0) { it + 1 }, sequenceOf("a", "b")) { n, s -> "$n$s" }
        assertEquals(listOf("0a", "0b", "1a"), result.take(3).toList())
    }

    @Test
    fun iterableReturnsList() {
        val result: List<Pair<Int, String>> = cartesianProduct(listOf(1, 2), setOf("a"))
        assertEquals(listOf(1 to "a", 2 to "a"), result)
    }

    @Test
    fun emptyInputGivesEmptyResult() {
        assertEquals(emptyList(), cartesianProduct(listOf(1, 2), emptyList<String>()))
    }

    @Test
    fun maxArityIsGenerated() {
        val result = cartesianProduct(
            listOf(1, 2),
            listOf(1, 2),
            listOf(1, 2),
            listOf(1, 2),
            listOf(1, 2),
            listOf(1, 2),
        ) { a, b, c, d, e, f -> a + b + c + d + e + f }
        assertEquals(64, result.size)
        assertEquals(12, result.last())
    }
}
