package com.example.domain.model.testing

import com.example.domain.model.coverage.Coverage
import io.kotest.property.Arb
import io.kotest.property.arbitrary.arbitrary
import io.kotest.property.arbitrary.bigDecimal
import io.kotest.property.arbitrary.boolean
import io.kotest.property.arbitrary.byte
import io.kotest.property.arbitrary.char
import io.kotest.property.arbitrary.double
import io.kotest.property.arbitrary.duration
import io.kotest.property.arbitrary.float
import io.kotest.property.arbitrary.int
import io.kotest.property.arbitrary.javaInstant
import io.kotest.property.arbitrary.kotlinInstant
import io.kotest.property.arbitrary.localDate
import io.kotest.property.arbitrary.localDateTime
import io.kotest.property.arbitrary.localTime
import io.kotest.property.arbitrary.long
import io.kotest.property.arbitrary.map
import io.kotest.property.arbitrary.offsetDateTime
import io.kotest.property.arbitrary.orNull
import io.kotest.property.arbitrary.period
import io.kotest.property.arbitrary.set
import io.kotest.property.arbitrary.short
import io.kotest.property.arbitrary.string
import io.kotest.property.arbitrary.uByte
import io.kotest.property.arbitrary.uInt
import io.kotest.property.arbitrary.uLong
import io.kotest.property.arbitrary.uShort
import io.kotest.property.arbitrary.uuid
import io.kotest.property.arbitrary.year
import io.kotest.property.arbitrary.yearMonth
import io.kotest.property.arbitrary.zonedDateTime
import java.math.BigDecimal
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime
import java.time.OffsetDateTime
import java.time.Period
import java.time.Year
import java.time.YearMonth
import java.time.ZonedDateTime
import java.util.UUID
import kotlin.time.Duration

/** The representative values and the generator of [Coverage]. */
object CoverageSamples : Samples<Coverage>(), ArbFactory<Coverage> {
    // TODO: basic を業務上ありがちな値に直し、境界・特徴のある代表値を basic.copy(...) で足す
    val basic by representative {
        Coverage(
            text = "sample",
            count = 1,
            total = 1L,
            small = 1,
            tiny = 1,
            ratio = 1.0,
            rate = 1f,
            enabled = false,
            initial = 'a',
            unsignedCount = 1u,
            unsignedTotal = 1uL,
            unsignedSmall = 1u.toUShort(),
            unsignedTiny = 1u.toUByte(),
            timeout = Duration.parse("1h"),
            at = kotlin.time.Instant.parse("2026-01-01T00:00:00Z"),
            javaAt = java.time.Instant.parse("2026-01-01T00:00:00Z"),
            day = LocalDate.parse("2026-01-01"),
            dateTime = LocalDateTime.parse("2026-01-01T00:00:00"),
            time = LocalTime.parse("09:00"),
            offsetDateTime = OffsetDateTime.parse("2026-01-01T00:00:00Z"),
            zonedDateTime = ZonedDateTime.parse("2026-01-01T00:00:00Z"),
            period = Period.ofDays(1),
            year = Year.of(2026),
            yearMonth = YearMonth.parse("2026-01"),
            uuid = UUID.fromString("00000000-0000-0000-0000-000000000001"),
            amount = BigDecimal("1"),
            scores = mapOf("sample" to 1),
            optional = setOf(1L),
        )
    }

    override fun arbFactory(): Arb<Coverage> = arbitrary {
        Coverage(
            text = Arb.string().bind(),
            count = Arb.int().bind(),
            total = Arb.long().bind(),
            small = Arb.short().bind(),
            tiny = Arb.byte().bind(),
            ratio = Arb.double().bind(),
            rate = Arb.float().bind(),
            enabled = Arb.boolean().bind(),
            initial = Arb.char().bind(),
            unsignedCount = Arb.uInt().bind(),
            unsignedTotal = Arb.uLong().bind(),
            unsignedSmall = Arb.uShort().bind(),
            unsignedTiny = Arb.uByte().bind(),
            timeout = Arb.duration().bind(),
            at = Arb.kotlinInstant().bind(),
            javaAt = Arb.javaInstant().bind(),
            day = Arb.localDate().bind(),
            dateTime = Arb.localDateTime().bind(),
            time = Arb.localTime().bind(),
            offsetDateTime = Arb.offsetDateTime().bind(),
            zonedDateTime = Arb.zonedDateTime().bind(),
            period = Arb.period().bind(),
            year = Arb.year().bind(),
            yearMonth = Arb.yearMonth().bind(),
            uuid = Arb.uuid().bind(),
            amount = Arb.bigDecimal().bind(),
            scores = Arb.map(Arb.string(), Arb.int()).bind(),
            optional = Arb.set(Arb.long()).orNull().bind(),
        )
    }
}
