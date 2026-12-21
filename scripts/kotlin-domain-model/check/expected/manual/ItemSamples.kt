package com.example.domain.model.testing

import com.example.domain.model.item.Item
import io.kotest.property.Arb
import io.kotest.property.arbitrary.arbitrary
import io.kotest.property.arbitrary.list
import io.kotest.property.arbitrary.orNull
import io.kotest.property.arbitrary.string

/** The representative values and the generator of [Item]. */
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

    override fun arbFactory(): Arb<Item> = arbitrary {
        Item(
            id = ItemIdSamples.arb().bind(),
            name = Arb.string().bind(),
            category = CategorySamples.arb().bind(),
            status = ItemStatusSamples.arb().bind(),
            tags = Arb.list(Arb.string()).bind(),
            note = Arb.string().orNull().bind(),
        )
    }
}
