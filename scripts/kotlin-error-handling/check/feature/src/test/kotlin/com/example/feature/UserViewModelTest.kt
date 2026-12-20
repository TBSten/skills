package com.example.feature

import com.example.domain.error.AppError
import com.example.testing.error.HandleErrorForTest
import com.example.testing.error.HandleWarningForTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs
import kotlin.test.assertNull
import kotlin.test.assertTrue
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.yield
import kotlinx.io.IOException

class UserViewModelTest {
    private val handleError = HandleErrorForTest()
    private val handleWarning = HandleWarningForTest()

    private fun TestScope.viewModel(api: UserApi) =
        UserViewModel(scope = this, repository = UserRepository(api), handleError = handleError, handleWarning = handleWarning)

    @Test
    fun networkFailureIsRetriedThenReportedAsAppError() = runTest {
        var calls = 0
        val vm = viewModel { calls++; throw IOException("offline") }
        vm.onLoad("1").join()
        assertEquals(3, calls)
        assertIs<AppError.Network>(handleError.errors.single())
        assertNull(vm.user)
    }

    @Test
    fun transientFailureRecoversByRetry() = runTest {
        var calls = 0
        val vm = viewModel { id -> if (calls++ == 0) throw IOException("offline") else User(id, "Alice") }
        vm.onLoad("1").join()
        assertEquals(User("1", "Alice"), vm.user)
        assertTrue(handleError.errors.isEmpty())
    }

    @Test
    fun blankNameIsAWarningAndTheScreenStillShows() = runTest {
        val vm = viewModel { id -> User(id, "") }
        vm.onLoad("1").join()
        assertEquals("(no name)", vm.user?.name)
        assertEquals(listOf("UserViewModel.onLoad: name is blank", "id=1"), handleWarning.warnings.single())
        assertTrue(handleError.errors.isEmpty())
    }

    @Test
    fun cancellationIsNotReportedAsError() = runTest {
        val never = CompletableDeferred<User>()
        val vm = viewModel { never.await() }
        val job = vm.onLoad("1")
        yield() // launch した処理を await まで進める
        job.cancel()
        job.join()
        assertTrue(job.isCancelled)
        assertTrue(handleError.errors.isEmpty())
    }
}
