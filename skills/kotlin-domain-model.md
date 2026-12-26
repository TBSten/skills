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
| organize | "Move the models in the feature modules to domain" | Lists the models outside `:domain:model` and proposes what to move, then has a script move what the user chose and fix the imports |
| review | "Review the domain model conventions" | Has a script look for missing Samples and extra dependencies of `:domain:model`, then reads the code for the conventions the script cannot catch and reports |

## What you get

### Module layout

`:domain:model` is the module in the middle that feature, data and the other modules refer to, and it depends on no other module.
Values for tests and Previews live in `:domain:model:testing`.

```text
:feature:item --+
:feature:cart --+--> :domain:model <-- :domain:model:testing (Samples, Arb) <-- tests / Previews
:data ----------+
```

When the project's convention keeps a single `:domain` module, read these as `:domain` and `:domain:testing`.

### Samples and Arb

Each model gets a `<Type>Samples` object.
Representative values are listed with `by representative`, and each one starts from `basic` and writes only what differs.
`arb()` is the generator with the representatives added as edge cases, so property-based tests also try the representatives.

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

### Generating Arb with KSP

When KSP is chosen in setup, a function returning an `Arb` (`itemArb()` in the example above) is generated for each `Samples` annotated with `@GenerateArb`.
Adding a property to a model does not require touching `arbFactory()`.
The parameters are the `Arb` of each property, with defaults, so you can change only some of them.

```kotlin
// Fix only the name, make 80% sold out, never sold out
ItemSamples.itemArb(name = Arb.constant("fixed"))
ItemStatusSamples.itemStatusArb(onSaleWeight = 2, soldOutWeight = 8)
ItemStatusSamples.itemStatusArb(soldOutWeight = 0)
```

<details>
<summary>Default Arb per type</summary>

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

</details>

For the bundled scripts and the full conventions, see [`SKILL.md`](./kotlin-domain-model/SKILL.md) and [`references/conventions.md`](./kotlin-domain-model/references/conventions.md).

## Requirements and known limitations

- Checked on a Kotlin/JVM project with Kotlin 2.5.0, KSP 2.3.16 and kotest 6.3.0. CI runs [`scripts/kotlin-domain-model/check/run.sh`](../scripts/kotlin-domain-model/check/run.sh)
- Using KSP in the `commonMain` of Kotlin Multiplatform and Previews on Android have not been checked
- When a property's type contains itself (a tree, for example) or has no `Arb` in kotest, that parameter of the generated function gets no default. Pass an `Arb` for it in `arbFactory()`
