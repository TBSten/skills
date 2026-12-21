package com.example.domain.model.coverage

import java.math.BigDecimal
import java.time.LocalDateTime
import java.time.LocalTime
import java.time.OffsetDateTime
import java.time.Period
import java.time.Year
import java.time.YearMonth
import java.time.ZonedDateTime
import java.util.UUID
import kotlin.time.Duration
import kotlin.time.Instant

/** Every type with a ready-made Arb. Only for checking scaffold_samples.py and the KSP processor; not a real model. */
data class Coverage(
    val text: String,
    val count: Int,
    val total: Long,
    val small: Short,
    val tiny: Byte,
    val ratio: Double,
    val rate: Float,
    val enabled: Boolean,
    val initial: Char,
    val unsignedCount: UInt,
    val unsignedTotal: ULong,
    val unsignedSmall: UShort,
    val unsignedTiny: UByte,
    val timeout: Duration,
    val at: Instant,
    val javaAt: java.time.Instant,
    val day: java.time.LocalDate,
    val dateTime: LocalDateTime,
    val time: LocalTime,
    val offsetDateTime: OffsetDateTime,
    val zonedDateTime: ZonedDateTime,
    val period: Period,
    val year: Year,
    val yearMonth: YearMonth,
    val uuid: UUID,
    val amount: BigDecimal,
    val scores: Map<String, Int>,
    val optional: Set<Long>?,
)

/** A sealed type that refers back to itself: the arguments of And / Not have no default. */
sealed interface Condition {
    data class And(val left: Condition, val right: Condition) : Condition

    data class Not(val condition: Condition) : Condition

    data object Always : Condition
}
