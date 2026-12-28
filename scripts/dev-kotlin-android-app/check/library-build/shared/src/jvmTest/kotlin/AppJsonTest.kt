import arrow.core.NonEmptyList
import arrow.core.Option
import arrow.core.Some
import arrow.core.nonEmptyListOf
import com.eygraber.uri.Uri
import com.example.app.json.AppJson
import kotlinx.collections.immutable.ImmutableList
import kotlinx.collections.immutable.ImmutableMap
import kotlinx.collections.immutable.ImmutableSet
import kotlinx.collections.immutable.persistentListOf
import kotlinx.collections.immutable.persistentMapOf
import kotlinx.collections.immutable.persistentSetOf
import kotlinx.datetime.DatePeriod
import kotlinx.datetime.DayOfWeek
import kotlinx.datetime.LocalDate
import kotlinx.datetime.LocalDateTime
import kotlinx.datetime.LocalTime
import kotlinx.datetime.Month
import kotlinx.datetime.UtcOffset
import kotlinx.datetime.YearMonth
import kotlinx.serialization.Contextual
import kotlinx.serialization.Serializable
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json
import kotlinx.serialization.modules.EmptySerializersModule
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.time.Duration
import kotlin.time.Duration.Companion.seconds
import kotlin.time.ExperimentalTime
import kotlin.time.Instant
import kotlin.uuid.ExperimentalUuidApi
import kotlin.uuid.Uuid

/** install app-json が置いた AppJson の設定と、AppSerializersModule に足された登録を確かめる。 */
@OptIn(ExperimentalTime::class, ExperimentalUuidApi::class)
class AppJsonTest {
    enum class Plan { Free, Pro }

    @Serializable
    data class User(val name: String, val plan: Plan = Plan.Free, val nickname: String? = null)

    @Test
    fun unknownKeyIsIgnored() =
        assertEquals(User("a"), AppJson.decodeFromString("""{"name":"a","added":{"later":1}}"""))

    @Test
    fun unknownEnumAndNullFallBackToDefault() {
        assertEquals(User("a"), AppJson.decodeFromString("""{"name":"a","plan":"Enterprise"}"""))
        assertEquals(User("a"), AppJson.decodeFromString("""{"name":"a","plan":null}"""))
        assertFailsWith<SerializationException> { AppJson.decodeFromString<User>("""{"name":null}""") }
    }

    @Test
    fun defaultIsWrittenAndNullIsNot() {
        assertEquals("""{"name":"a","plan":"Free"}""", AppJson.encodeToString(User("a")))
        val patchJson = Json(AppJson) { explicitNulls = true }
        assertEquals("""{"name":"a","plan":"Free","nickname":null}""", patchJson.encodeToString(User("a")))
    }

    @Test
    fun missingNullableWithoutDefaultIsNull() = assertEquals(NoDefault(null), AppJson.decodeFromString("{}"))

    @Serializable
    data class NoDefault(val memo: String?)

    @Test
    fun failureMessageHasNoInput() {
        val brokenInputs = listOf(
            """{"name":"secret@example.com""",
            """{"name":["secret@example.com"]}""",
            """{"nickname":"secret@example.com"}""",
        )
        brokenInputs.forEach { input ->
            val failure = assertFailsWith<SerializationException> { AppJson.decodeFromString<User>(input) }
            assertFalse("secret@example.com" in failure.toString(), failure.toString())
        }
    }

    /** 自分で serializer を持つ型は、登録も @Contextual も要らない。 */
    @Serializable
    data class Standard(
        val date: LocalDate,
        val dateTime: LocalDateTime,
        val time: LocalTime,
        val yearMonth: YearMonth,
        val month: Month,
        val dayOfWeek: DayOfWeek,
        val offset: UtcOffset,
        val period: DatePeriod,
        val at: Instant,
        val timeout: Duration,
        val id: Uuid,
    )

    @Test
    fun standardTypesNeedNoRegistration() {
        val value = Standard(
            date = LocalDate(2026, 12, 28),
            dateTime = LocalDateTime(2026, 12, 28, 9, 0),
            time = LocalTime(9, 0),
            yearMonth = YearMonth(2026, 12),
            month = Month.DECEMBER,
            dayOfWeek = DayOfWeek.MONDAY,
            offset = UtcOffset(hours = 9),
            period = DatePeriod(days = 3),
            at = Instant.fromEpochSeconds(0),
            timeout = 30.seconds,
            id = Uuid.NIL,
        )
        val json = listOf(
            """"date":"2026-12-28"""",
            """"dateTime":"2026-12-28T09:00"""",
            """"time":"09:00"""",
            """"yearMonth":"2026-12"""",
            """"month":"DECEMBER"""",
            """"dayOfWeek":"MONDAY"""",
            """"offset":"+09:00"""",
            """"period":"P3D"""",
            """"at":"1970-01-01T00:00:00Z"""",
            """"timeout":"PT30S"""",
            """"id":"${Uuid.NIL}"""",
        ).joinToString(",", prefix = "{", postfix = "}")
        assertEquals(json, AppJson.encodeToString(value))
        assertEquals(value, AppJson.decodeFromString(json))
    }

    @Serializable
    data class Link(val url: Uri)

    @Test
    fun uriNeedsNoRegistration() {
        val link = Link(Uri.parse("https://example.com/a?b=c"))
        assertEquals("""{"url":"https://example.com/a?b=c"}""", AppJson.encodeToString(link))
        assertEquals(link, AppJson.decodeFromString(AppJson.encodeToString(link)))
    }

    @Serializable
    data class Registered(
        @Contextual val names: NonEmptyList<@Contextual String>,
        @Contextual val memo: Option<@Contextual String>,
        @Contextual val tags: ImmutableList<LocalDate>,
        @Contextual val ids: ImmutableSet<Int>,
        @Contextual val users: ImmutableMap<String, User>,
    )

    @Test
    fun arrowAndImmutableCollectionsAreRegistered() {
        val value = Registered(
            names = nonEmptyListOf("a", "b"),
            memo = Some("m"),
            tags = persistentListOf(LocalDate(2026, 12, 28)),
            ids = persistentSetOf(1, 2),
            users = persistentMapOf("k" to User("a")),
        )
        val json = """{"names":["a","b"],"memo":"m","tags":["2026-12-28"],"ids":[1,2],""" +
            """"users":{"k":{"name":"a","plan":"Free"}}}"""
        assertEquals(json, AppJson.encodeToString(value))
        assertEquals(value, AppJson.decodeFromString(json))
        // 登録が無ければ失敗する (登録が効いていることの確かめ)
        val unregistered = Json(AppJson) { serializersModule = EmptySerializersModule() }
        assertFailsWith<SerializationException> { unregistered.encodeToString(value) }
    }
}
