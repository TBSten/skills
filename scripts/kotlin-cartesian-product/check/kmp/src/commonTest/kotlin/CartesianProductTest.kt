import com.example.shared.cartesianProduct
import kotlin.test.Test
import kotlin.test.assertEquals

class CartesianProductTest {
    @Test
    fun sequenceWithTransform() {
        val result = cartesianProduct(sequenceOf(1, 2), sequenceOf("a", "b")) { n, s -> "$n$s" }
        assertEquals(listOf("1a", "1b", "2a", "2b"), result.toList())
    }

    @Test
    fun iterableReturnsTriple() {
        assertEquals(
            listOf(Triple(1, "a", true), Triple(2, "a", true)),
            cartesianProduct(listOf(1, 2), listOf("a"), listOf(true)),
        )
    }
}
