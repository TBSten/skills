package com.example.domain.model.testing

import com.example.domain.model.item.ItemId
import io.kotest.property.Arb
import io.kotest.property.arbitrary.map
import io.kotest.property.arbitrary.string

/** The representative values and the generator of [ItemId]. */
object ItemIdSamples : Samples<ItemId>(), ArbFactory<ItemId> {
    // TODO: basic を業務上ありがちな値に直し、境界・特徴のある代表値を basic.copy(...) で足す
    val basic by representative {
        ItemId(
            value = "sample",
        )
    }

    override fun arbFactory(): Arb<ItemId> = Arb.string().map(::ItemId)
}
