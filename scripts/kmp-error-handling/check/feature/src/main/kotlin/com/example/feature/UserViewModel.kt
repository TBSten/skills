package com.example.feature

import com.example.common.coroutines.retryIf
import com.example.domain.error.AppError
import com.example.domain.error.HandleError
import com.example.domain.error.HandleWarning
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch

/**
 * fix-abnormal-cases の振り分けを一通り使う例。
 * - 一時的な失敗 (shouldAutoRetry) はリトライし、尽きたら Error
 * - 名前が空のユーザーは表示は続けつつ Warning
 * - ユーザー操作は handleError.invokeSuspend で囲む
 */
class UserViewModel(
    private val scope: CoroutineScope,
    private val repository: UserRepository,
    private val handleError: HandleError,
    private val handleWarning: HandleWarning,
) {
    var user: User? = null
        private set

    fun onLoad(id: String): Job = scope.launch {
        handleError.invokeSuspend {
            val loaded = suspend { repository.fetch(id) }
                .retryIf(maxRetryCount = 2) { it is AppError && it.shouldAutoRetry }
                .invoke()
            if (loaded.name.isBlank()) {
                handleWarning("UserViewModel.onLoad: name is blank", "id=$id")
            }
            user = loaded.copy(name = loaded.name.ifBlank { "(no name)" })
        }
    }
}
