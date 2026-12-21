package com.example.domain.model.item

data class Item(
    val id: ItemId,
    val name: String,
    val category: Category,
    val status: ItemStatus,
    val tags: List<String>,
    val note: String?,
)

@JvmInline
value class ItemId(val value: String)
