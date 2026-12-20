package com.example.feature

import com.example.data.error.toAppError
import com.example.common.coroutines.runSuspendCatching

data class User(val id: String, val name: String)

/** 通信部分。テストでは Fake に差し替える。 */
fun interface UserApi {
    suspend fun fetch(id: String): User
}

/** Data 層の境界: 生の例外は toAppError() で 1 回だけ AppError に変換する (conventions §2)。 */
class UserRepository(private val api: UserApi) {
    suspend fun fetch(id: String): User =
        runSuspendCatching { api.fetch(id) }
            .getOrElse { throw it.toAppError() }
}
