import org.junit.Assert.assertEquals
import org.junit.Test

/** A JUnit 4 test that was there before kotest: it has to keep running next to the FreeSpec ones. */
class LegacyTest {
    @Test
    fun addStillRuns() {
        assertEquals(3, add(a = 1, b = 2))
    }
}
