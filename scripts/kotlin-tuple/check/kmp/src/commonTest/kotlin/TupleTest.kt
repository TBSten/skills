import com.acme.tuple.Tuple8
import com.acme.tuple.allNotNullOrNull
import com.acme.tuple.allSuccessOrFailure
import com.acme.tuple.tupleOf
import kotlin.test.Test
import kotlin.test.assertEquals

class TupleTest {
    @Test
    fun tupleUpToMax() {
        val t: Tuple8<Int, Int, Int, Int, Int, Int, Int, Int> = tupleOf(1, 2, 3, 4, 5, 6, 7, 8)
        assertEquals(8, t.eighth)
    }

    @Test
    fun allNotNullAndResult() {
        assertEquals(tupleOf(1, "a"), allNotNullOrNull(1, "a"))
        assertEquals(Result.success(tupleOf(1, "a")), tupleOf(Result.success(1), Result.success("a")).allSuccessOrFailure())
    }
}
