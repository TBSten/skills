package com.example.orders

data class Order(val id: String, val customer: String, val amount: Int, val coupon: String?)

// Pair / Triple では 4 つ以上をまとめられず、名前の無いクラスが増えている
fun summarize(orders: List<Order>): Triple<Int, Int, Int> =
    Triple(orders.size, orders.sumOf { it.amount }, orders.count { it.coupon != null })
