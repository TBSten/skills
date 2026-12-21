package com.example.feature.item

import com.example.domain.model.coverage.Condition
import com.example.domain.model.folder.Folder
import com.example.domain.model.item.Category
import com.example.domain.model.item.ItemId
import com.example.domain.model.item.ItemStatus
import com.example.domain.model.testing.CategorySamples
import com.example.domain.model.testing.ConditionSamples
import com.example.domain.model.testing.CoverageSamples
import com.example.domain.model.testing.FolderSamples
import com.example.domain.model.testing.ItemIdSamples
import com.example.domain.model.testing.ItemSamples
import com.example.domain.model.testing.ItemStatusSamples
import com.example.domain.model.testing.arb
import com.example.domain.model.testing.categoryArb
import com.example.domain.model.testing.folderArb
import com.example.domain.model.testing.itemArb
import com.example.domain.model.testing.itemIdArb
import com.example.domain.model.testing.itemStatusArb
import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.collections.shouldContainAll
import io.kotest.matchers.collections.shouldContainExactly
import io.kotest.matchers.ints.shouldBeInRange
import io.kotest.matchers.shouldBe
import io.kotest.property.Arb
import io.kotest.property.RandomSource
import io.kotest.property.arbitrary.constant
import io.kotest.property.arbitrary.take
import io.kotest.property.checkAll

class DomainModelTest : FreeSpec({
    "Samples" - {
        "代表値は宣言順に property 名で並ぶ" {
            ItemSamples.representatives.map { it.name } shouldContainExactly listOf("basic", "emptyName", "soldOut")
        }
        "代表値は basic.copy で差分だけを書ける" {
            ItemSamples.emptyName shouldBe ItemSamples.basic.copy(name = "")
        }
    }

    "arb" - {
        "代表値が edge case として出る" {
            val random = RandomSource.seeded(seed = 1)
            val edgecases = List(200) { ItemSamples.arb().edgecase(rs = random)?.value }
            edgecases.shouldContainAll(ItemSamples.basic, ItemSamples.emptyName, ItemSamples.soldOut)
        }
        "Stub の UseCase と組み合わせて性質を確かめられる" {
            checkAll(ItemSamples.arb()) { item ->
                val getItemListUseCase = GetItemListUseCase { listOf(item) }
                val available = getItemListUseCase.availableItems()
                available.isEmpty() shouldBe (item.status !is ItemStatus.OnSale || item.name.isEmpty())
            }
        }
        "Stub には Samples の代表値をそのまま渡せる" {
            val getItemListUseCase = GetItemListUseCase { listOf(ItemSamples.basic, ItemSamples.soldOut, ItemSamples.emptyName) }
            getItemListUseCase.availableItems() shouldBe listOf(ItemSamples.basic)
        }
    }

    "KSP が生成した Arb" - {
        "引数ごとに Arb を差し替えられる" {
            val items = ItemSamples.itemArb(name = Arb.constant("固定")).take(count = 20, rs = RandomSource.seeded(seed = 2)).toList()
            items.map { it.name }.toSet() shouldBe setOf("固定")
        }
        "sealed の Arb は全ての subclass を出す" {
            val statuses: List<ItemStatus> = ItemStatusSamples.arb().take(count = 200, rs = RandomSource.seeded(seed = 3)).toList()
            statuses.map { it::class }.toSet() shouldBe setOf(ItemStatus.OnSale::class, ItemStatus.Reserved::class, ItemStatus.SoldOut::class)
        }
        "sealed の Arb は subclass ごとの重みで出る割合を変えられる" {
            val statuses = ItemStatusSamples.itemStatusArb(
                onSaleWeight = 8,
                reservedWeight = 0,
                soldOutWeight = 2,
            ).take(count = 1000, rs = RandomSource.seeded(seed = 6)).toList()
            statuses.none { it is ItemStatus.Reserved } shouldBe true
            statuses.count { it is ItemStatus.OnSale } shouldBeInRange 700..900
        }
        "enum の Arb は値ごとの重みで出る割合を変えられる" {
            val categories = CategorySamples.categoryArb(
                foodWeight = 1,
                dailyGoodsWeight = 0,
                otherWeight = 3,
            ).take(count = 1000, rs = RandomSource.seeded(seed = 10)).toList()
            categories.none { it == Category.DailyGoods } shouldBe true
            categories.count { it == Category.OTHER } shouldBeInRange 650..850
        }
        "value class の Arb は中身の Arb を map したもの" {
            ItemIdSamples.itemIdArb(value = Arb.constant("id-1")).take(count = 3, rs = RandomSource.seeded(seed = 7)).toList() shouldBe
                List(3) { ItemId("id-1") }
        }
        "kotest に Arb のある型は全て既定値で生成できる" {
            CoverageSamples.arb().take(count = 20, rs = RandomSource.seeded(seed = 8)).toList().size shouldBe 20
        }
        "自分自身を含む sealed は呼ぶ側が深さを決める" {
            val conditions = ConditionSamples.arb().take(count = 100, rs = RandomSource.seeded(seed = 9)).toList()
            conditions.map { it::class }.toSet() shouldBe setOf(Condition.And::class, Condition.Not::class, Condition.Always::class)
        }
        "自分自身を含む model は呼ぶ側が深さを決める" {
            val folders: List<Folder> = FolderSamples.arb().take(count = 50, rs = RandomSource.seeded(seed = 4)).toList()
            folders.flatMap { it.children }.flatMap { it.children } shouldBe emptyList()
            FolderSamples.folderArb(children = Arb.constant(emptyList()), icon = Arb.constant(null))
                .take(count = 1, rs = RandomSource.seeded(seed = 5))
                .single()
                .children shouldBe emptyList()
        }
    }
})
