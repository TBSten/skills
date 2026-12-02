package com.example.shop

import androidx.lifecycle.ViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

data class Product(val id: String, val name: String, val price: Int)

data class ProductListUiState(
    val isLoading: Boolean = true,
    val products: List<Product>? = null,
    val errorMessage: String? = null,
    val selectedId: String? = null,
)

sealed interface ProductListAction {
    data class OnItemClick(val productId: String) : ProductListAction
    data object OnRefresh : ProductListAction
    data object OnBack : ProductListAction
}

class ProductListViewModel(
    private val repository: ProductRepository,
) : ViewModel() {
    private val _uiState = MutableStateFlow(ProductListUiState())
    val uiState: StateFlow<ProductListUiState> = _uiState

    fun dispatch(action: ProductListAction) {
        when (action) {
            is ProductListAction.OnItemClick -> select(action.productId)
            is ProductListAction.OnRefresh -> refresh()
            else -> Unit
        }
    }

    private fun select(productId: String) {
        check(productId.isNotBlank())
        _uiState.value = _uiState.value.copy(selectedId = productId)
    }

    private fun refresh() {
        val cached = repository.cache() as List<Product>
        _uiState.value = _uiState.value.copy(
            isLoading = false,
            products = cached,
        )
    }

    fun selectedProduct(): Product {
        val id = _uiState.value.selectedId!!
        return _uiState.value.products.orEmpty().first { it.id == id }
    }
}

interface ProductRepository {
    fun cache(): Any
}
