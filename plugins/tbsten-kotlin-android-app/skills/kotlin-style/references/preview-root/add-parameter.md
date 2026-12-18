# PreviewRoot の種別・Environment を足す

プロジェクトの型に合わせて `xxxParameter` の種別や Environment (CompositionLocal の control) を足すときの手順。`PreviewRoot` が入っている前提 (無ければ `references/preview-root/setup.md`)。

## 決まり

- 1 種別 1 ファイル。`PreviewRoot` と同じ package に `<型>Parameter.kt` を作り、`PreviewRootScope` の拡張プロパティとして定義する。`PreviewRootScope` 自体は触らない
- 名前は `<型を小文字で始めたもの>Parameter` (`userParameter`・`ratingParameter`)
- KDoc に、何を変えられるかと `## Example` を書く
- `nullable`・`state`・`row` / `dropdown` / `radio` は factory が持っているので、種別ごとに作らない
- 足したら、その module をコンパイルして確かめる

## どの形で足すか

| 型の性質 | 形 |
|---|---|
| 見たい値がいくつか決まっている (UI の状態・ドメインの型・画像) | 候補から選ぶ種別 |
| 専用の入力 UI で変えたい | editor を持つ種別 |
| 数として slider / 入力欄 / ステッパーで変えたい | 数値の種別 |
| その Preview でしか使わない | 種別を作らず `choiceParameter` か `.editor { }` |
| 引数ではなく CompositionLocal で渡している | Environment |

### 候補から選ぶ種別

```kotlin
/**
 * A `User` picked in interactive preview: a guest, or one with a name too long for one line.
 *
 * ## Example
 *
 * ```kotlin
 * user = userParameter(default = User.Sample),
 * ```
 */
val PreviewRootScope.userParameter: PreviewParameterFactory<User>
    get() = parameterFactory(
        name = "user",
        default = User.Sample,
        hints = listOf(
            "Guest" to User.Guest,
            "Long name" to User.Sample.copy(name = "a".repeat(n = 100)),
        ),
    )
```

- `hints` には、レイアウトや分岐が変わる値を並べる (空・長い・エラー・読み込み中)
- テーマの色のように Composable の中でしか取れない値を `hints` に使うときは、getter に `@Composable` を付ける (`val PreviewRootScope.xxxParameter: … @Composable get() = …`)

### editor を持つ種別

```kotlin
val PreviewRootScope.ratingParameter: PreviewParameterFactory<Rating>
    get() = parameterFactory(
        name = "rating",
        default = Rating.Zero,
    ) { value, onValueChange ->
        RatingBar(
            rating = value,
            onRatingChange = onValueChange,
        )
    }
```

- editor には `PreviewChoiceEditor`・`PreviewNumberEditor`・`PreviewSliderEditor`・`PreviewSwitchEditor`・`PreviewTextEditor` を組み合わせて使える

### 数値の種別

```kotlin
val PreviewRootScope.percentParameter: PreviewRangedParameterFactory<Percent>
    get() = rangedParameterFactory(
        name = "percent",
        default = Percent(value = 0),
        range = Percent(value = 0)..Percent(value = 100),
        number = PreviewNumber(
            toDouble = { it.value.toDouble() },
            fromDouble = { Percent(value = it.roundToInt()) },
            step = 1.0,
            label = { "${it.value}%" },
        ),
    )
```

- 型は `Comparable` であること。既定の見せ方を変えるなら `style = PreviewNumberStyle.Field` などを渡す

### 種別を作らない

```kotlin
state = choiceParameter(
    default = UiState.Loaded,
    hints = listOf(
        "Loading" to UiState.Loading,
        "Error" to UiState.Error,
    ),
    name = "state",
),
```

### Environment

Composable が CompositionLocal から読むもの (デザインシステムのテーマ・ログイン中のユーザー・feature flag) は、`PreviewEnvironment` を実装した object を 1 ファイルで作り、`ProjectPreviewEnvironments.kt` のリストに足す。全ての Preview のパネルの Environment に出る。

```kotlin
internal object FeatureFlagEnvironment : PreviewEnvironment {
    @Composable
    override fun PreviewRootScope.Provide(content: @Composable () -> Unit) {
        val newHome = choiceParameter(
            default = LocalFeatureFlags.current.newHome,
            hints = listOf(
                "On" to true,
                "Off" to false,
            ),
            name = "newHome",
        )
        CompositionLocalProvider(
            LocalFeatureFlags provides FeatureFlags(newHome = newHome),
            content = content,
        )
    }
}
```

- `content` は必ず 1 回、値によらず同じ場所で呼ぶ。`if` で包み方を変えると、切り替えたときに Preview の中の状態 (パラメータの値) が消える
- 既定値は今の CompositionLocal の値にする。触るまでは何も変えない Environment になる
