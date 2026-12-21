package com.example.domain.model.testing

import com.example.domain.model.item.Price
import io.kotest.property.Arb

/** The representative values and the generator of [Price]. */
@GenerateArb(Price::class)
object PriceSamples : Samples<Price>(), ArbFactory<Price> {
    // TODO: basic を業務上ありがちな値に直し、境界・特徴のある代表値を basic.copy(...) で足す
    val basic by representative {
        Price(
            yen = 1L,
        )
    }

    override fun arbFactory(): Arb<Price> = priceArb()
}
