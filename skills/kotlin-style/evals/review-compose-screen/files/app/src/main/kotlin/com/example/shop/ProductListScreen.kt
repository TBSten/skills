package com.example.shop

import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material3.Card
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect

interface Analytics {
    fun logScreenView(name: String)
}

@Composable
fun ProductListScreen(
    uiState: ProductListUiState,
    widthDp: Int,
    analytics: Analytics,
    dispatch: (ProductListAction) -> Unit,
) {
    LaunchedEffect(Unit) {
        analytics.logScreenView("product_list")
    }
    LazyVerticalGrid(columns = GridCells.Fixed(columnsFor(widthDp))) {
        items(uiState.products.orEmpty()) { product ->
            ProductCard(product, true, null) {
                dispatch(ProductListAction.OnItemClick(product.id))
            }
        }
    }
}

private fun columnsFor(widthDp: Int): Int = when (widthDp / 300) {
    0 -> 1
    1 -> 2
    else -> 3
}

@Composable
private fun ProductCard(
    product: Product,
    showPrice: Boolean,
    badge: String?,
    onClick: () -> Unit,
) {
    Card(onClick = onClick) {
        Text(text = product.name)
        if (showPrice) Text(text = "${product.price} 円")
        badge?.let { Text(text = it) }
    }
}
