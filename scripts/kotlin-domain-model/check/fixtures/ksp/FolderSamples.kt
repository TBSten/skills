package com.example.domain.model.testing

import com.example.domain.model.folder.Folder
import io.kotest.property.Arb
import io.kotest.property.arbitrary.constant
import io.kotest.property.arbitrary.javaInstant
import io.kotest.property.arbitrary.list
import io.kotest.property.arbitrary.orNull
import java.net.URI
import java.time.Instant

/** scaffold_samples.py が TODO にした引数 (自分自身を含む children と、kotest に Arb の無い URI の icon) を埋めたもの。 */
@GenerateArb(Folder::class)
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
    val nested by representative { basic.copy(children = listOf(basic)) }

    override fun arbFactory(): Arb<Folder> =
        folderArb(
            children = Arb.list(
                gen = folderArb(
                    children = Arb.constant(emptyList()),
                    createdAt = Arb.javaInstant(),
                    icon = Arb.constant(null),
                ),
                range = 0..2,
            ),
            createdAt = Arb.javaInstant(),
            icon = Arb.constant(URI("https://example.com/icon.png")).orNull(),
        )
}
