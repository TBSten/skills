package com.example.domain.model.testing

import com.example.domain.model.item.Price
import io.kotest.property.Arb
import io.kotest.property.arbitrary.long
import io.kotest.property.arbitrary.map

/** The representative values and the generator of [Price]. */
object PriceSamples : Samples<Price>(), ArbFactory<Price> {
    // TODO: basic を業務上ありがちな値に直し、境界・特徴のある代表値を basic.copy(...) で足す
    val basic by representative {
        Price(
            yen = 1L,
        )
    }

    override fun arbFactory(): Arb<Price> = Arb.long().map(::Price)
}
