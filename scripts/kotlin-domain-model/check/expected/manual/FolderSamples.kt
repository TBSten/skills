package com.example.domain.model.testing

import com.example.domain.model.folder.Folder
import io.kotest.property.Arb
import io.kotest.property.arbitrary.arbitrary
import io.kotest.property.arbitrary.javaInstant
import io.kotest.property.arbitrary.set
import io.kotest.property.arbitrary.string
import java.time.Instant

/** The representative values and the generator of [Folder]. */
object FolderSamples : Samples<Folder>(), ArbFactory<Folder> {
    // TODO: basic を業務上ありがちな値に直し、境界・特徴のある代表値を basic.copy(...) で足す
    val basic by representative {
        Folder(
            name = "sample",
            children = emptyList(),
            itemIds = setOf(ItemIdSamples.basic),
            createdAt = Instant.parse("2026-01-01T00:00:00Z"),
            icon = null,
        )
    }

    override fun arbFactory(): Arb<Folder> = arbitrary {
        Folder(
            name = Arb.string().bind(),
            children = TODO("List<Folder> の Arb").bind(),
            itemIds = Arb.set(ItemIdSamples.arb()).bind(),
            createdAt = Arb.javaInstant().bind(),
            icon = TODO("URI? の Arb").bind(),
        )
    }
}
