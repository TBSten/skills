package com.example.domain.model.folder

import com.example.domain.model.item.ItemId
import java.net.URI
import java.time.Instant

/** A folder holds folders: its Arb cannot default `children` (it refers back to Folder), nor `icon` (no Arb for URI). */
data class Folder(
    val name: String,
    val children: List<Folder>,
    val itemIds: Set<ItemId>,
    val createdAt: Instant,
    val icon: URI?,
)
