package com.example.feature.home

import com.example.feature.item.Shop

/** Uses Shop from another module: inventory.py marks Shop as "shared". */
fun homeTitle(shop: Shop): String = "${shop.name} のホーム"
