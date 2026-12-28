// dev_app.py install で入れた library が commonMain から使えるかを、それぞれ 1 か所ずつ触って確かめる
import androidx.compose.runtime.Composable
import androidx.compose.runtime.mutableStateListOf
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.navigation3.runtime.NavKey
import androidx.navigation3.ui.NavDisplay
import androidx.navigation3.runtime.entryProvider
import arrow.core.Either
import arrow.core.right
import co.touchlab.kermit.Logger
import coil3.compose.AsyncImage
import com.example.app.json.AppJson
import dev.zacsweers.metro.DependencyGraph
import dev.zacsweers.metro.Inject
import dev.zacsweers.metro.createGraph
import io.ktor.client.HttpClient
import io.ktor.client.call.body
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.plugins.contentnegotiation.ContentNegotiation
import io.ktor.client.request.get
import io.ktor.serialization.kotlinx.json.json
import kotlinx.datetime.LocalDate
import kotlinx.datetime.TimeZone
import kotlinx.datetime.toLocalDateTime
import kotlinx.serialization.Serializable
import kotlin.time.Instant

@Serializable
data class Greeting(val message: String)

fun epochDate(): LocalDate = Instant.fromEpochSeconds(0).toLocalDateTime(TimeZone.UTC).date

suspend fun fetchGreeting(engine: HttpClientEngine): Greeting {
    val client = HttpClient(engine) { install(ContentNegotiation) { json(AppJson) } }
    Logger.withTag("library-build").i { "fetch greeting" }
    return client.get("https://example.com/greeting").body()
}

fun parsed(value: String): Either<String, Int> = value.toInt().right()

val nameKey: Preferences.Key<String> = stringPreferencesKey("name")

@Inject
class Clock2(val zone: TimeZone)

@DependencyGraph
interface AppGraph {
    val zone: TimeZone
    @dev.zacsweers.metro.Provides
    fun provideZone(): TimeZone = TimeZone.UTC
}

fun graphZone(): TimeZone = createGraph<AppGraph>().zone

@Serializable
data object Home : NavKey

@Composable
fun App() {
    val backStack = mutableStateListOf<NavKey>(Home)
    NavDisplay(
        backStack = backStack,
        entryProvider = entryProvider {
            entry<Home> { AsyncImage(model = "https://example.com/a.png", contentDescription = null) }
        },
    )
}

fun bytesOf(text: String): okio.ByteString = okio.ByteString.run { text.encodeUtf8() }

fun ticks(): kotlinx.coroutines.flow.Flow<Int> = kotlinx.coroutines.flow.flowOf(1, 2)

interface Greeter {
    fun greet(name: String): String
}

@Composable
fun Unstyled() {
    com.composeunstyled.UnstyledButton(onClick = {}) {}
}

fun hostOf(url: String): String? = com.eygraber.uri.Uri.parse(url).host

class CounterViewModel : androidx.lifecycle.ViewModel() {
    val names: kotlinx.collections.immutable.ImmutableList<String> = kotlinx.collections.immutable.persistentListOf("a")
}

@Composable
fun counter(): Int {
    val vm = androidx.lifecycle.viewmodel.compose.viewModel { CounterViewModel() }
    androidx.lifecycle.viewmodel.navigation3.rememberViewModelStoreNavEntryDecorator<NavKey>()
    return kotlinx.coroutines.flow.MutableStateFlow(vm.names.size).collectAsStateWithLifecycle().value
}

data class Profile(val name: String)

val profileName: arrow.optics.Lens<Profile, String> = arrow.optics.Lens(
    get = { it.name },
    set = { p, n -> p.copy(name = n) },
)

suspend fun both(): Pair<Int, Int> = arrow.fx.coroutines.parZip({ 1 }, { 2 }) { a, b -> a to b }
