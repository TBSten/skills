# add-model: model を足し、Samples を用意する

model を `:domain:model` に足し、`scripts/scaffold_samples.py` で `<型名>Samples` のひな形を作り、代表値を埋める。
既にある model に Samples が無いとき (review の `missing-samples`) も、Step 3 から行う。
置き場所・package・KSP を使うかは `.claude/rules/kotlin-domain-model.md` の「配置先」に書いてある。

## Step 1: 型を決める

`references/conventions.md` の「2. 何を model にするか」に沿って型を決める。

- 業務の言葉で名前を付ける。API・DB・画面の形に引きずられない (DTO・Entity・UiState はそれぞれの層に置く)
- ID・金額など意味のある値は `value class` にする
- 状態の種類は `sealed interface` か `enum class` にする
- 決めにくいとき (既存の型と重なる・どの層のものか曖昧) はユーザーに案を出して確かめる

## Step 2: `:domain:model` に書く

`:domain:model` の source set の、型に合う package に置く。プロジェクトモジュールや framework の型を使わない。

## Step 3: Samples のひな形を作る

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/scaffold_samples.py --project <ルート> \
  --model <:domain:model の source set> --testing <testing の source set>:<package> [--type <型名>] [--dry-run]
```

- `--type` を省くと、Samples の無い全ての model に作る。既にある `<型名>Samples.kt` は書き換えない (`exists` に出る)
- testing の package に `GenerateArb.kt` があれば (setup で KSP を選んだ)、`@GenerateArb` と `arbFactory() = xxxArb()` の形で書く。無ければ `arbitrary { }` の形で書く
- data class・value class・enum を書く。sealed など script が書けない型は `manual` に出るので、Step 4 の形で手で書く
- 最終行の JSON の `todos` に、script が決められなかった値 (`TODO("...")` にした所) が出る

## Step 4: 代表値と TODO を埋める

- `basic` の値を、その業務でありがちな値に直す (`"sample"` のままにしない)。ひな形の TODO コメントは消す
- 境界や特徴のある値を `val <名前> by representative { basic.copy(...) }` で足す。空文字・0・上限・`null`・状態の違い (売り切れ) など、テストや Preview で見分けたい値を選ぶ。名前は値の特徴にする
- `TODO("...")` を埋める
  - kotest に `Arb` の無い型: その型の `Arb` を組み立てる (`Arb.constant(...)`・`arbitrary { }`・`Arb.string().map(::Url)` など)。KSP の形では `xxxArb(icon = ...)` の引数に渡す
  - 自分自身を含む型 (木構造): 深さを抑える。子は `emptyList()` の葉か、深さ 1 の `xxxArb(children = Arb.constant(emptyList()))` にする
- sealed を手で書くとき:
  - KSP の形: `@GenerateArb(<型名>::class)` を付け、`arbFactory() = <型名>Arb()`。subclass ごとの重みは `<型名>Arb(soldOutWeight = 1, onSaleWeight = 3)` で変えられる
  - `arbitrary { }` の形: `Arb.choose(3 to onSaleArb, 1 to Arb.constant(SoldOut))` のように subclass ごとの `Arb` を重み付きで並べる
  - 代表値は `basic` と、subclass ごとに 1 つずつ

## Step 5: 確かめる

- `:domain:model:testing` をビルドする (KSP の形なら生成された関数が使えることもここで分かる)
- review モードの `check.py` を実行し、error が 0 件であることを確かめる
- model を使うコード (UseCase・Repository・ViewModel) とテストを書くときは、値を `<型名>Samples` から取る
