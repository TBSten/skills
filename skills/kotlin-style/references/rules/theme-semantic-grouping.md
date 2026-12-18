---
id: theme-semantic-grouping
tags: [compose]
category: compose
detect: review
summary: Theme は定数の寄せ集めにせず、デザインや UI/UX の設計上意味のあるまとまりでデータをまとめる
---

# theme-semantic-grouping

- Theme (色・文字・余白・形など) を、値の種類ごとに並べただけの定数の寄せ集めにしない。デザインや UI/UX の設計上で意味のあるまとまり (役割・部品・状態) でデータをまとめる
- 使う側は「何の色か」で選べるようにする。`Blue500` や `Gray200` のような生の値を画面から直接使わせない
- 見分け方: `object AppColors { val Blue500 = ...; val Gray200 = ... }` のように値の名前が見た目そのもの、画面のコードが `Color(0xFF...)` や生の値を直接使っている、役割の違う値が同じ定数を共有して片方だけ変えられない

```kotlin
// NG: 定数の寄せ集め
object AppColors {
    val Blue500 = Color(0xFF2962FF)
    val Gray200 = Color(0xFFEEEEEE)
    val Red500 = Color(0xFFD50000)
}

// OK: 役割でまとめる
@Immutable
data class AppColorScheme(
    val surface: SurfaceColors,
    val action: ActionColors,
    val status: StatusColors,
)

@Immutable
data class ActionColors(
    val primary: Color,
    val onPrimary: Color,
    val disabled: Color,
)
```
