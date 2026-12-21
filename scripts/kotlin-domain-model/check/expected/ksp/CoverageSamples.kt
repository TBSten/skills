package com.example.domain.model.testing

import com.example.domain.model.coverage.Coverage
import io.kotest.property.Arb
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
@GenerateArb(Coverage::class)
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

    override fun arbFactory(): Arb<Coverage> = coverageArb()
}
