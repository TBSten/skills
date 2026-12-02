package cart

fun legacyTotal(prices: Map<String, Int>, id: String): Int = prices[id]!!

fun legacyName(value: Any): String = value as String
