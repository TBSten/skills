package com.example.domain.model.testing

import com.example.domain.model.folder.Folder
import io.kotest.property.Arb
import io.kotest.property.arbitrary.arbitrary
import io.kotest.property.arbitrary.javaInstant
import io.kotest.property.arbitrary.list
import io.kotest.property.arbitrary.set
import io.kotest.property.arbitrary.string
import java.time.Instant

/** KSP を使わないときの、自分自身を含む model の Samples。 */
object FolderSamples : Samples<Folder>(), ArbFactory<Folder> {
    val basic by representative {
        Folder(
            name = "仕事",
            children = emptyList(),
            itemIds = setOf(ItemIdSamples.basic),
            createdAt = Instant.parse("2026-01-01T00:00:00Z"),
            icon = null,
        )
    }

    override fun arbFactory(): Arb<Folder> = arbitrary {
        Folder(
            name = Arb.string().bind(),
            children = Arb.list(gen = leaf(), range = 0..2).bind(),
            itemIds = Arb.set(ItemIdSamples.arb()).bind(),
            createdAt = Arb.javaInstant().bind(),
            icon = null,
        )
    }

    private fun leaf(): Arb<Folder> = arbitrary {
        Folder(
            name = Arb.string().bind(),
            children = emptyList(),
            itemIds = emptySet(),
            createdAt = Arb.javaInstant().bind(),
            icon = null,
        )
    }
}
