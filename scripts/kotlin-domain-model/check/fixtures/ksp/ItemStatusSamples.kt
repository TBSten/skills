package com.example.domain.model.testing

import com.example.domain.model.item.ItemStatus
import io.kotest.property.Arb
import java.time.LocalDate

/** The representative values and the generator of [ItemStatus]. scaffold_samples.py は sealed を書かないので手で書いたもの。 */
@GenerateArb(ItemStatus::class)
object ItemStatusSamples : Samples<ItemStatus>(), ArbFactory<ItemStatus> {
    val basic by representative { ItemStatus.OnSale(price = PriceSamples.basic) }
    val reserved by representative { ItemStatus.Reserved(until = LocalDate.parse("2026-01-31")) }
    val soldOut by representative { ItemStatus.SoldOut }

    override fun arbFactory(): Arb<ItemStatus> = itemStatusArb()
}
