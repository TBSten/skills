# kotlin-domain-model

[日本語](./kotlin-domain-model.ja.md)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill that gathers the domain models of a Kotlin (JVM / Android / Multiplatform) project into a `:domain:model` module.
For each model, it prepares named representative values (`Samples`) for tests and Compose Previews, and a property-based-testing generator (a kotest `Arb`), in `:domain:model:testing`.

## Installation

```bash
gh skill install tbsten/skills kotlin-domain-model
```

## Usage

The skill picks one of four modes from what you ask.

| Mode | Example request | What it does |
|---|---|---|
| setup | "Create the modules to organize the domain models" | Prepares `:domain:model` and `:domain:model:testing`, and puts in the `Samples` / `ArbFactory` base (plus the processor when KSP is used) and the conventions as a rule |
| add-model | "Add an `Order` model", "Write the Samples of this data class" | Writes the model in `:domain:model`, has a script write the `OrderSamples` skeleton, and fills in the representative values |
| organize | "Move the models in the feature modules to domain" | Lists the models outside `:domain:model`, decides what to move, and has a script move them and fix the imports |
| review | "Review the domain model conventions" | Has a script look for missing Samples and extra dependencies of `:domain:model`, then reads the code for the conventions the script cannot catch and reports |

## Module layout

`:domain:model` is the module in the middle that feature, data and the other modules refer to.
It depends on no other module, so no dependency cycle can form.
Values for tests and Previews live in `:domain:model:testing`.

```text
:feature:item --+
:feature:cart --+--> :domain:model <-- :domain:model:testing (Samples, Arb) <-- tests / Previews
:data ----------+
```

When the project's convention keeps a single `:domain` module, read these as `:domain` and `:domain:testing`.

## Samples and Arb

Each model gets a `<Type>Samples` object.
Representative values are listed with `by representative`, and each one starts from `basic` and writes only what differs.
`arb()` is the generator of `arbFactory()` with the representatives added as edge cases, so property-based tests also try the representatives (`basic` and `emptyName` in the example below).

```kotlin
@GenerateArb(Item::class) // only when KSP is used
object ItemSamples : Samples<Item>(), ArbFactory<Item> {
    val basic by representative {
        Item(
            id = ItemIdSamples.basic,
            name = "Apple",
            status = ItemStatusSamples.basic,
        )
    }
    val emptyName by representative { basic.copy(name = "") }
    val soldOut by representative { basic.copy(status = ItemStatusSamples.soldOut) }

    override fun arbFactory(): Arb<Item> = itemArb() // without KSP, write arbitrary { ... } by hand
}

// Tests: pass representatives to a stub, and check a property including the representatives
val getItemListUseCase = GetItemListUseCase { listOf(ItemSamples.basic, ItemSamples.soldOut) }
checkAll(ItemSamples.arb()) { item -> ... }

// Compose Preview: the names of the representatives become the names of the previews
class ItemProvider : NamedPreviewParameterProvider<Item>(
    builder = { ItemSamples.representatives.forEach { add(it.name to it.value) } },
)
```

## Generating Arb with KSP

When KSP is chosen in setup, functions returning an `Arb` are generated for each `Samples` annotated with `@GenerateArb`.
Adding a property to a model does not require touching `arbFactory()`.
The parameters are the `Arb` of each property, with defaults, so you can change only some of them.

```kotlin
// Generated functions (excerpt)
fun ItemSamples.itemArb(
    id: Arb<ItemId> = ItemIdSamples.arb(),
    name: Arb<String> = Arb.string(),
    status: Arb<ItemStatus> = ItemStatusSamples.arb(),
): Arb<Item> = arbitrary { Item(id = id.bind(), name = name.bind(), status = status.bind()) }

fun ItemIdSamples.itemIdArb(value: Arb<String> = Arb.string()): Arb<ItemId> = value.map(::ItemId)

fun ItemStatusSamples.itemStatusArb(
    onSale: Arb<ItemStatus.OnSale> = ItemStatusSamples.onSaleArb(),
    soldOut: Arb<ItemStatus.SoldOut> = ItemStatusSamples.soldOutArb(),
    onSaleWeight: Int = 1,
    soldOutWeight: Int = 1,
): Arb<ItemStatus> = Arb.choose(onSaleWeight to onSale, soldOutWeight to soldOut)

// Callers: fix only the name, make 80% sold out, never sold out
ItemSamples.itemArb(name = Arb.constant("fixed"))
ItemStatusSamples.itemStatusArb(onSaleWeight = 2, soldOutWeight = 8)
ItemStatusSamples.itemStatusArb(soldOutWeight = 0)
```

| Type | Default `Arb` |
|---|---|
| Primitives such as `String` and `Int`, unsigned types such as `UInt` | `Arb.string()`, `Arb.int()` and so on |
| `kotlin.time.Duration` / `Instant`, `java.time` dates and times, `UUID`, `BigDecimal` | The kotest `Arb` of the same name (`Arb.duration()`, `Arb.localDate()` and so on) |
| `List` / `Set` / `Map`, nullable | Built from the element `Arb`: `Arb.list(...)`, `.orNull()` |
| value class | The `Arb` of the content, `map(::ItemId)` |
| enum | `Arb.choose` with a weight `xxxWeight: Int = 1` per entry |
| sealed | `Arb.choose` with an `Arb` and a weight `xxxWeight: Int = 1` per subclass |
| object | `Arb.constant(...)` |
| A model with `Samples` | `<Type>Samples.arb()` (the representatives also come out as edge cases) |
| A model without `Samples` | A function generated in the same file |

When a property's type contains itself (a tree, for example) or has no `Arb` in kotest, its parameter gets no default.
Pass an `Arb` for that parameter in `arbFactory()`. For a type that contains itself, limit the depth of that `Arb`.

## The organize flow

[`inventory.py`](./kotlin-domain-model/scripts/inventory.py) lists the models outside `:domain:model` with the modules that use them.

```text
shared Shop :feature:item feature/item/src/main/kotlin/.../Shop.kt:4 used_by=:feature:home
layer ItemListUiState :feature:item feature/item/src/main/kotlin/.../ItemListUiState.kt:7 used_by=-
```

- `shared` is a type that other modules use too, the first candidate to move
- `layer` is a type whose name ends with a layer word such as `Dto` or `UiState`, which usually stays in its layer
- The AI proposes what to move, and the user decides

[`move_model.py`](./kotlin-domain-model/scripts/move_model.py) does the move.
It fixes the package line, the imports and the references from the same package, and tells which modules lack a dependency on `:domain:model`.

## Bundled files

| File | Content | Placed in |
|---|---|---|
| [`Samples.kt`](./kotlin-domain-model/assets/kotlin/Samples.kt) | Base class listing the representatives (`by representative`, `representatives`) | `:domain:model:testing` |
| [`ArbFactory.kt`](./kotlin-domain-model/assets/kotlin/ArbFactory.kt) | Interface creating the `Arb`, and `arb()` that adds the representatives as edge cases | `:domain:model:testing` |
| [`GenerateArb.kt`](./kotlin-domain-model/assets/kotlin/GenerateArb.kt) | Annotation marking what KSP generates (only when KSP is used) | `:domain:model:testing` |
| [`assets/ksp/`](./kotlin-domain-model/assets/ksp/) | KSP processor generating the `Arb` functions (only when KSP is used) | Processor module |
| [`references/conventions.md`](./kotlin-domain-model/references/conventions.md) | The conventions. setup adds a table of locations and puts it in `.claude/rules/kotlin-domain-model.md` | Rule |

## Bundled scripts

| Script | Mode | What it does |
|---|---|---|
| [`setup.py`](./kotlin-domain-model/scripts/setup.py) | setup | Places the base code, the processor and the rule. A second run changes nothing. Files edited by hand are overwritten only with `--force` |
| [`scaffold_samples.py`](./kotlin-domain-model/scripts/scaffold_samples.py) | add-model / setup | Writes the `<Type>Samples` skeleton from the model's parameters. The form follows whether KSP is used, and values it cannot decide become `TODO` and are listed |
| [`inventory.py`](./kotlin-domain-model/scripts/inventory.py) | organize | Lists the models outside `:domain:model` and the modules that use them |
| [`move_model.py`](./kotlin-domain-model/scripts/move_model.py) | organize | Moves a model file into `:domain:model` and fixes the references across the project |
| [`check.py`](./kotlin-domain-model/scripts/check.py) | review | Finds missing Samples, missing `basic`, parameters a hand-written `arbFactory()` leaves out, and framework imports and module dependencies of `:domain:model` |

## Verification status

[`scripts/kotlin-domain-model/check/run.sh`](../scripts/kotlin-domain-model/check/run.sh) (CI: [`.github/workflows/kotlin-domain-model-check.yml`](../.github/workflows/kotlin-domain-model-check.yml)) checks the following.

- In a Kotlin/JVM project with Kotlin 2.5.0, KSP 2.3.16 and kotest 6.3.0, the base code and the processor placed by setup.py build, and tests using the generated `Arb` pass
- The types checked are every kind in the table of "Generating Arb with KSP", plus a data class and a sealed type that contain themselves
- The output of scaffold_samples.py matches the expected files, with and without KSP, and compiles
- check.py returns 0 findings on a project with no violations, and detects missing Samples, framework imports and module dependencies once they are added
- inventory.py tells types used by other modules from layer types, and the project builds and its tests pass after move_model.py moves a model

Using KSP in the `commonMain` of Kotlin Multiplatform and Previews on Android have not been checked.
