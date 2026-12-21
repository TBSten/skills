import kotlin.coroutines.cancellation.CancellationException
import kotlinx.coroutines.DisposableHandle
import kotlinx.coroutines.Job

// references/rules/invoke-on-completion-callbacks.md の拡張 (そのままの写し)
fun Job.invokeOnCompletion(
    onSuccess: () -> Unit,
    onCancel: (CancellationException) -> Unit,
    onFailure: (Throwable) -> Unit,
): DisposableHandle = invokeOnCompletion { cause ->
    if (cause == null) {
        onSuccess()
    } else if (cause is CancellationException) {
        onCancel(cause)
    } else {
        onFailure(cause)
    }
}
