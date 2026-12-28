package {{package}}

import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.json.Json

/**
 * アプリで使う [Json]。JSON を読み書きする所は、ライブラリ標準の `Json` ではなくこれを使う。
 *
 * 一部だけ設定を変えたいときは、これを元に作る。
 *
 * ```kotlin
 * // null を明示して送る API (PATCH で値を消すなど)
 * val PatchJson = Json(AppJson) { explicitNulls = true }
 * ```
 */
@OptIn(ExperimentalSerializationApi::class)
val AppJson: Json = Json {
    // サーバーが項目を足しても、公開済みのアプリが落ちないようにする
    ignoreUnknownKeys = true

    // 知らない enum の値や、null を許さない項目への null は、既定値で読む (既定値が無ければ失敗する)
    coerceInputValues = true

    // 無い項目は null として読み、null の項目は書かない
    explicitNulls = false

    // 既定値のままの項目も書く (ライブラリの既定では省かれ、送ったつもりの値がサーバーに届かない)
    encodeDefaults = true

    // 例外のメッセージに JSON の中身を載せない (ログやクラッシュレポートに個人情報を残さない)
    exceptionsWithDebugInfo = false

    serializersModule = AppSerializersModule
}
