package com.example.domain.model.testing

import com.example.domain.model.coverage.Condition
import io.kotest.property.Arb
import io.kotest.property.arbitrary.choice
import io.kotest.property.arbitrary.constant

/** KSP を使わないときの、自分自身を含む sealed の Samples (深さ 1)。 */
object ConditionSamples : Samples<Condition>(), ArbFactory<Condition> {
    val basic by representative { Condition.Always }

    override fun arbFactory(): Arb<Condition> {
        val leaf = Condition.Always
        return Arb.choice(
            Arb.constant(Condition.And(left = leaf, right = leaf)),
            Arb.constant(Condition.Not(condition = leaf)),
            Arb.constant(leaf),
        )
    }
}
