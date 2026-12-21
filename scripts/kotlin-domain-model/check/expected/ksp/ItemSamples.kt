package com.example.domain.model.testing

import com.example.domain.model.item.Item
import io.kotest.property.Arb

/** The representative values and the generator of [Item]. */
@GenerateArb(Item::class)
object ItemSamples : Samples<Item>(), ArbFactory<Item> {
    // TODO: basic を業務上ありがちな値に直し、境界・特徴のある代表値を basic.copy(...) で足す
    val basic by representative {
        Item(
            id = ItemIdSamples.basic,
            name = "sample",
            category = CategorySamples.food,
            status = ItemStatusSamples.basic,
            tags = listOf("sample"),
            note = "sample",
        )
    }

    override fun arbFactory(): Arb<Item> = itemArb()
}
