package com.example.domain.model.testing

import com.example.domain.model.item.ItemStatus
import io.kotest.property.Arb
import io.kotest.property.arbitrary.arbitrary
import io.kotest.property.arbitrary.choose
import io.kotest.property.arbitrary.constant
import io.kotest.property.arbitrary.localDate
import java.time.LocalDate

/** KSP を使わないときの sealed の Samples。 */
object ItemStatusSamples : Samples<ItemStatus>(), ArbFactory<ItemStatus> {
    val basic by representative { ItemStatus.OnSale(price = PriceSamples.basic) }
    val reserved by representative { ItemStatus.Reserved(until = LocalDate.parse("2026-01-31")) }
    val soldOut by representative { ItemStatus.SoldOut }

    override fun arbFactory(): Arb<ItemStatus> = Arb.choose(
        3 to arbitrary { ItemStatus.OnSale(price = PriceSamples.arb().bind()) },
        1 to arbitrary { ItemStatus.Reserved(until = Arb.localDate().bind()) },
        1 to Arb.constant(ItemStatus.SoldOut),
    )
}
