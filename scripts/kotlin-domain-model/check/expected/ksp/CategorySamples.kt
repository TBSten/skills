package com.example.domain.model.testing

import com.example.domain.model.item.Category
import io.kotest.property.Arb

/** The representative values and the generator of [Category]. */
@GenerateArb(Category::class)
object CategorySamples : Samples<Category>(), ArbFactory<Category> {
    val food by representative { Category.Food }
    val dailyGoods by representative { Category.DailyGoods }
    val other by representative { Category.OTHER }

    override fun arbFactory(): Arb<Category> = categoryArb()
}
