package com.example.feature.item

import com.example.domain.model.item.Item
import com.example.domain.model.item.ItemStatus

/** Returns the items to show in the list. */
fun interface GetItemListUseCase {
    suspend operator fun invoke(): List<Item>
}

/** Items that can be bought now: on sale and with a name. */
suspend fun GetItemListUseCase.availableItems(): List<Item> =
    invoke().filter { item -> item.status is ItemStatus.OnSale && item.name.isNotEmpty() }

/** Returns the shop the items belong to. */
fun interface GetShopUseCase {
    suspend operator fun invoke(): Shop
}
