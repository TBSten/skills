package com.example.feature.item

import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.shouldBe

class ShopTest : FreeSpec({
    "同じ package のテストからも、移したあとの Shop を使える" {
        val getShopUseCase = GetShopUseCase { Shop(id = "shop-1", name = "八百屋") }
        getShopUseCase().name shouldBe "八百屋"
    }
})
