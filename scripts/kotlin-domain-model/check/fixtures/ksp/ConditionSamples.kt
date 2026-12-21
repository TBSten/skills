package com.example.domain.model.testing

import com.example.domain.model.coverage.Condition
import io.kotest.property.Arb
import io.kotest.property.arbitrary.constant

/** 自分自身を含む sealed。KSP は And / Not の Arb に既定値を付けないので、深さ 1 で組み立てる。 */
@GenerateArb(Condition::class)
object ConditionSamples : Samples<Condition>(), ArbFactory<Condition> {
    val basic by representative { Condition.Always }
    val not by representative { Condition.Not(condition = basic) }

    override fun arbFactory(): Arb<Condition> {
        val leaf = Arb.constant(Condition.Always)
        return conditionArb(
            and = andArb(
                left = leaf,
                right = leaf,
            ),
            not = notArb(condition = leaf),
        )
    }
}
