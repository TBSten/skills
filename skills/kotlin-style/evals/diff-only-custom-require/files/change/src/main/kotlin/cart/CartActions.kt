package cart

data class Cart(val items: Map<String, Int>)

fun Cart.addItem(itemId: String, quantity: Int): Cart = action {
    require(quantity > 0) { "quantity must be positive: $quantity" }
    copy(items = items + (itemId to (items[itemId] ?: 0) + quantity))
}

fun Cart.removeItem(itemId: String): Cart {
    val current = items[itemId]!!
    return copy(items = if (current <= 1) items - itemId else items + (itemId to current - 1))
}
