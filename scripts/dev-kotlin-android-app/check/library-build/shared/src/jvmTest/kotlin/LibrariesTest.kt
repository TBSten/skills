import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.headersOf
import app.cash.turbine.test
import dev.mokkery.answering.returns
import dev.mokkery.every
import dev.mokkery.mock
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.test.runTest
import kotlinx.datetime.LocalDate
import kotlinx.datetime.TimeZone
import kotlin.test.Test
import kotlin.test.assertEquals

class LibrariesTest {
    @Test
    fun datetime() = assertEquals(LocalDate(1970, 1, 1), epochDate())

    @Test
    fun ktorWithSerialization() = runBlocking {
        val engine = MockEngine {
            respond("""{"message":"hi"}""", headers = headersOf(HttpHeaders.ContentType, "application/json"))
        }
        assertEquals(Greeting("hi"), fetchGreeting(engine))
    }

    @Test
    fun metroGraph() = assertEquals(TimeZone.UTC, graphZone())

    @Test
    fun turbineWithCoroutinesTest() = runTest {
        ticks().test {
            assertEquals(1, awaitItem())
            assertEquals(2, awaitItem())
            awaitComplete()
        }
    }

    @Test
    fun mokkery() {
        val greeter = mock<Greeter> { every { greet("a") } returns "hi a" }
        assertEquals("hi a", greeter.greet("a"))
    }

    @Test
    fun okio() = assertEquals(2, bytesOf("hi").size)

    @Test
    fun uri() = assertEquals("example.com", hostOf("https://example.com/a"))

    @Test
    fun arrowOpticsAndFx() = runTest {
        assertEquals(Profile("b"), profileName.set(Profile("a"), "b"))
        assertEquals(1 to 2, both())
    }
}
