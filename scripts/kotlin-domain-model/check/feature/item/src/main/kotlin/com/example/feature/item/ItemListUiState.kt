package com.example.feature.item

import com.example.domain.model.item.Item

/** A screen state: inventory.py marks it as "layer" (stays in the feature module). */
data class ItemListUiState(
    val shop: Shop,
    val items: List<Item>,
)
