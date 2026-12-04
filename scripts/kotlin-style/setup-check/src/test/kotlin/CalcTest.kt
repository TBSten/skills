import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.shouldBe

class CalcTest : FreeSpec({
    "add" - {
        "2 つの数を足した結果になる" {
            add(a = 1, b = 2) shouldBe 3
        }
    }
})
