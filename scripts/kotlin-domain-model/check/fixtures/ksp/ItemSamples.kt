package com.example.domain.model.testing

import com.example.domain.model.item.Item
import io.kotest.property.Arb

/** The representative values and the generator of [Item]. */
@GenerateArb(Item::class)
object ItemSamples : Samples<Item>(), ArbFactory<Item> {
    val basic by representative {
        Item(
            id = ItemIdSamples.basic,
            name = "りんご",
            category = CategorySamples.food,
            status = ItemStatusSamples.basic,
            tags = listOf("果物"),
            note = null,
        )
    }
    val emptyName by representative { basic.copy(name = "") }
    val soldOut by representative { basic.copy(status = ItemStatusSamples.soldOut) }

    override fun arbFactory(): Arb<Item> = itemArb()
}
