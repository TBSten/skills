// AppJsonUsageTest が見つける所 (行末に NG) と、見つけてはいけない所。ビルドはせず、Konsist に読ませるだけ。
package cases

import com.example.app.json.AppJson
import io.ktor.client.HttpClient
import io.ktor.client.plugins.contentnegotiation.ContentNegotiation
import io.ktor.http.ContentType
import io.ktor.serialization.kotlinx.json.DefaultJson
import io.ktor.serialization.kotlinx.json.json
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement

val encoded = Json.encodeToString(1) // NG
val decoded: Int = Json.decodeFromString("1") // NG
val inferred = Json.decodeFromString<Int>("1") // NG
val lenient = Json { isLenient = true } // NG
val typed: Json = Json { prettyPrint = true } // NG
val parenthesized = Json() { prettyPrint = true } // NG
val fromDefault = Json(Json) { prettyPrint = true } // NG
val fromDefaultNamed = Json(Json.Default) { prettyPrint = true } // NG
val fromNamed = Json(from = Json) { prettyPrint = true } // NG
val fromKtor = Json(DefaultJson) { prettyPrint = true } // NG
val defaultObject = Json.Default // NG
val passed = listOf(Json) // NG
val passedFirst = listOf(Json, AppJson) // NG
val elvis = null as Json? ?: Json // NG
val multiline = Json // NG
    .encodeToString(1)
val fullyQualified = kotlinx.serialization.json.Json.encodeToString(1) // NG
val inTemplate = "value: ${Json.encodeToString(1)}" // NG
val inRawTemplate = """
    1 行目
    value: ${Json.encodeToString(1)} // NG
"""

class DefaultParameter(private val json: Json = Json) // NG

val client = HttpClient {
    install(ContentNegotiation) { json() } // NG
}
val clientWithType = HttpClient {
    install(ContentNegotiation) { json(contentType = ContentType.Application.Json) } // NG
}
val ktorDefault = DefaultJson // NG

// ここから下は使ってよい
val app = AppJson.encodeToString(1)
val derived = Json(AppJson) { explicitNulls = true }
val derivedNamed = Json(from = AppJson) { explicitNulls = true }
val appClient = HttpClient {
    install(ContentNegotiation) { json(AppJson) }
}

class Api(private val json: Json)

class Nullable(private val json: Json? = null)

fun Json.decodeUser(text: String): Int = decodeFromString(text)
fun <T> Json.decodeAs(text: String): T = TODO()
fun use(block: Json.() -> Unit, other: (Json) -> Unit): Json = AppJson
fun isJson(value: Any): Boolean = value is Json
fun cast(value: Any): Json = value as Json
fun element(element: JsonElement): Map<String, Json> = emptyMap()
val type = Json::class
val text = "Json.encodeToString(1) や json()"
/* Json.encodeToString(1) */
/** [Json] や `Json.encodeToString` の説明 */
fun `Json を使う`() = Unit
