package com.example.domain.model.testing

import com.example.domain.model.item.Category
import io.kotest.property.Arb
import io.kotest.property.arbitrary.enum

/** The representative values and the generator of [Category]. */
object CategorySamples : Samples<Category>(), ArbFactory<Category> {
    val food by representative { Category.Food }
    val dailyGoods by representative { Category.DailyGoods }
    val other by representative { Category.OTHER }

    override fun arbFactory(): Arb<Category> = Arb.enum<Category>()
}
