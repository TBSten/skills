package fixtures

class Violations(private val api: Api) {
    suspend fun expressionBody(): Result<Int> = runCatching { api.get() }

    suspend fun blockBody(): Int {
        runCatching { api.get() }
        return try {
            api.get()
        } catch (e: Exception) {
            0
        }
    }

    suspend fun rethrowsCancellation(): Int = try {
        api.get()
    } catch (e: CancellationException) {
        throw e
    } catch (e: Exception) {
        0
    }

    suspend fun usesRunSuspendCatching(): Int = runSuspendCatching { api.get() }.getOrElse { throw it.toAppError() }

    fun notSuspend(): Int {
        val text = "runCatching { }"
        return runCatching { 1 }.getOrDefault(0)
    }

    fun builders() {
        scope.launch {
            runCatching { api.get() }
            items.forEach {
                runCatching { api.get() }
            }
        }
        try {
            x()
        } catch (e: Throwable) {
        }
        button.onClick = {
            runCatching { 1 }
        }
    }

    suspend fun ignored() {
        try { api.get() } catch (e: Throwable) { log(e); throw e }
        try { api.get() } catch (e: Exception) { log(e) } // kotlin-error-handling:ignore
    }
}

class ExpressionBody(private val api: Api) {
    suspend fun fetch(): List<Int> = try {
        api.get()
    } catch (e: Exception) {
        emptyList()
    }

    fun fetchSync(): List<Int> = try {
        api.get()
    } catch (e: Exception) {
        emptyList()
    }
}
