import com.example.tuple.Tuple4
import com.example.tuple.tupleOf
import com.example.util.cartesianProduct
import kotlin.test.Test
import kotlin.test.assertEquals

class CartesianProductTest {
    @Test
    fun returnsTupleFromFourArguments() {
        val result: List<Tuple4<Int, String, Boolean, Char>> =
            cartesianProduct(listOf(1, 2), listOf("a"), listOf(true), listOf('x', 'y'))
        assertEquals(
            listOf(
                tupleOf(1, "a", true, 'x'),
                tupleOf(1, "a", true, 'y'),
                tupleOf(2, "a", true, 'x'),
                tupleOf(2, "a", true, 'y'),
            ),
            result,
        )
    }

    @Test
    fun sequenceReturnsTupleUpToMax() {
        val result = cartesianProduct(
            sequenceOf(1),
            sequenceOf(2),
            sequenceOf(3),
            sequenceOf(4),
            sequenceOf(5),
            sequenceOf(6),
            sequenceOf(7),
            sequenceOf(8),
        )
        assertEquals(listOf(tupleOf(1, 2, 3, 4, 5, 6, 7, 8)), result.toList())
    }
}
