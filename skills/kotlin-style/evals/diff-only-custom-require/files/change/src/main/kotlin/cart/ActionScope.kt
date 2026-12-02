package cart

class CartActionException(val reason: String) : Exception("Cart action rejected: $reason")

class ActionScope {
    /** Rejects the action with a [CartActionException] instead of an IllegalArgumentException. */
    fun require(condition: Boolean, reason: () -> String) {
        if (!condition) throw CartActionException(reason = reason())
    }
}

fun <T> action(block: ActionScope.() -> T): T = ActionScope().block()
