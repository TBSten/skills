import com.example.tuple.Tuple4
import com.example.tuple.Tuple4Serializer
import com.example.tuple.allNotNullOrNull
import com.example.tuple.allSuccessOrNull
import com.example.tuple.awaitAll
import com.example.tuple.awaitAllCatching
import com.example.tuple.toList
import com.example.tuple.tupleOf
import kotlinx.coroutines.async
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.builtins.serializer
import kotlinx.serialization.json.Json
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

class TupleTest {
    @Test
    fun tupleOfAndToList() {
        val t: Tuple4<Int, String, Boolean, Double> = tupleOf(1, "a", true, 2.0)
        assertEquals("(1, a, true, 2.0)", t.toString())
        assertEquals(listOf<Any>(1, "a", true, 2.0), t.toList())
    }

    @Test
    fun serializerRoundTrip() {
        val serializer = Tuple4Serializer(Int.serializer(), String.serializer(), Boolean.serializer(), Double.serializer())
        val json = Json.encodeToString(serializer, tupleOf(1, "a", true, 2.0))
        assertEquals("""[1,"a",true,2.0]""", json)
        assertEquals(tupleOf(1, "a", true, 2.0), Json.decodeFromString(serializer, json))
    }

    @Test
    fun awaitAllKeepsTypes() = runTest {
        val (n, s) = awaitAll(async { 1 }, async { "a" })
        assertEquals(1, n)
        assertEquals("a", s)
    }

    @Test
    fun awaitAllCatchingIsolatesFailures() = runTest {
        val (ok, ng) = awaitAllCatching({ 1 }, { error("boom") })
        assertEquals(1, ok.getOrNull())
        assertTrue(ng.isFailure)
        assertNull(tupleOf(ok, ng).allSuccessOrNull())
    }

    @Test
    fun allNotNullOrNull() {
        val a: String? = "a"
        val b: Int? = null
        assertNull(allNotNullOrNull(a, b))
        assertEquals(tupleOf("a", 1), allNotNullOrNull(a, 1))
    }
}
