package com.example.domain.model.item

import java.time.LocalDate

sealed interface ItemStatus {
    data class OnSale(val price: Price) : ItemStatus

    data class Reserved(val until: LocalDate) : ItemStatus

    data object SoldOut : ItemStatus
}

@JvmInline
value class Price(val yen: Long)
