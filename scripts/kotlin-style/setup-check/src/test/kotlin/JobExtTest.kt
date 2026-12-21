import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.shouldBe
import kotlinx.coroutines.CoroutineExceptionHandler
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.awaitCancellation
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.launch

class JobExtTest : FreeSpec({
    "invokeOnCompletion" - {
        "正常に終わると onSuccess だけが呼ばれる" {
            val called = mutableListOf<String>()
            val job = CoroutineScope(Job()).launch { /* すぐ終わる */ }
            job.invokeOnCompletion(
                onSuccess = { called += "success" },
                onCancel = { called += "cancel" },
                onFailure = { called += "failure" },
            )
            job.join()
            called shouldBe listOf("success")
        }
        "キャンセルすると onCancel だけが呼ばれる" {
            val called = mutableListOf<String>()
            val job = CoroutineScope(Job()).launch { awaitCancellation() }
            job.invokeOnCompletion(
                onSuccess = { called += "success" },
                onCancel = { called += "cancel" },
                onFailure = { called += "failure" },
            )
            job.cancelAndJoin()
            called shouldBe listOf("cancel")
        }
        "例外で終わると onFailure がその例外で呼ばれる" {
            val called = mutableListOf<String>()
            val handler = CoroutineExceptionHandler { _, _ -> /* テストでは例外の報告を捨てる */ }
            val job = CoroutineScope(Job() + handler).launch { throw IllegalStateException("boom") }
            job.invokeOnCompletion(
                onSuccess = { called += "success" },
                onCancel = { called += "cancel" },
                onFailure = { called += "failure:${it.message}" },
            )
            job.join()
            called shouldBe listOf("failure:boom")
        }
    }
})
