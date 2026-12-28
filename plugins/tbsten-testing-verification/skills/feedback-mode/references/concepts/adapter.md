# adapter: 環境ごとに差し替える部分

フィードバックモードのうち、環境（Web・デスクトップ・モバイル…）で変わるのは画面側の下の **差し込み口** だけ。受け口・Sink・記録の形（`architecture.md`・`data.md`）は共通のまま使う。フレームワークのファイルは、この表の各行をそのフレームワークでどう埋めるかだけを書き、フレームワークに依らずプラットフォームで決まる型は platform のファイルに書く。どの環境に何があるかは `references/catalog.md` §1。

## 1. 差し込み口

| 差し込み口 | 何を埋めるか |
|---|---|
| `entry` 入口 | モードに入る手段。既存の debug menu・開発ツールバーがあればそこに 1 項目足す（新しく作らない。`policies.md` §2） |
| `pick` 部品の選択 | ポインタ・タップの位置から部品を決める（`ux-to-ai.md` R4） |
| `name` 部品の名前 | 道筋に使う名前の付け方（`ux-to-ai.md` R5）。既存のテスト用の識別子は書き換えない |
| `block` 操作を止める | モード中にアプリへ入力が届かないようにする（R3・`ux-to-ai.md` §3.3） |
| `collect` 文脈 | `getScreen`（画面 ID）・`getView`（画面の状態。モデルから）・`stateOf`（要素ごとのアプリ固有の状態）・`getEnv`（版・OS） |
| `logs` ログ | `getRecentLogs()` → `[{ ts, level, text }]`（古い順）と、任意の `logEvent(level, text)`。**既存のログ基盤を読むだけ**（`policies.md` §3） |
| `capture` スクショ | モードの UI を隠し、枠を描いてから撮る。撮れなければ `{ error }`（optional O1） |
| `transport` 送り方 | 画面 → 受け口（`architecture.md` §2）。結果は `{ ok, id, ref, error }`（`architecture.md` §4） |
| `exclude` 本番から外す | ビルド時に消す方法・実行時の保険・成果物の検査パターン（R1・`policies.md` §1） |
| `pointer` Agent への案内 | 記録の冒頭に書く 1 行（ソースの場所・ログの形・正本 docs） |

ひな形はどの環境でも、設定をこの表と同じ名前（`appName`・`pointer`・`getScreen`・`getView`・`getEnv`・`getRecentLogs`・`transport`…）で受ける。足りない差し込み口は、同じ名前で引数を足す。

## 2. 一覧に無い環境の adapter を作る

1. platform を決める（`references/catalog.md` §1）。platform のファイルがあれば、受け口への届かせ方・本番から外す仕組み・既存の基盤の探し方はそのまま使う。無ければ platform のファイルから作る（下の形）。
2. いちばん近いフレームワークのファイルを土台にする（DOM がある → dom、WebView + 別言語の本体 → tauri（受け口は HTTP の別プロセス）、DOM が無い → §3 と compose / swiftui）。
3. §1 の表を 1 行ずつ埋める。分からない行は「無し」でよい（`capture`・`logs` は省略できる。記録に「撮っていません」「ログ: 0 件」と出る）。
4. 受け口は `architecture.md` §2 の型から選ぶ。組み立てを JS で書けるなら `submitFeedback` + 好きな Sink、書けないなら HTTP の受け口に submission を送る（`references/platforms/receiver-node.md`）。
5. **実際に動かして確かめる**（`references/workflows/setup.md` 手順 8 と本番の成果物の検査）。skill に取り込むのは確かめたものだけ。
6. 1 枚に違うレイヤーを混ぜずに足し、`references/catalog.md` に行を足す（skill に取り込むなら contribute-skill の手順で）。フレームワークを替えても変わらないことは platform のファイル、プラットフォームを替えても変わらないことは `concepts/` に書く。

```markdown
# framework / <フレームワーク>          ← references/frameworks/<名前>.md
検証状況: <何の版で・どう動かして・何を確かめたか を 1〜2 行>
ひな形: `assets/templates/frameworks/<名前>/`（無ければ「無い」）
先に `references/platforms/<platform>.md` を読む。

## 差し込み口
| 差し込み口 | この環境での埋め方 |
（concepts/adapter.md §1 の行のうち、変わるものだけ）

## 本番から外す（platform のファイルに足すことだけ）
## この環境の注意
```

```markdown
# platform / <プラットフォーム>          ← references/platforms/<名前>.md
検証状況: <どのフレームワークで確かめたか>
ひな形: `assets/templates/platforms/<名前>/`（無ければ「無い」）

## 1. 受け口に届かせる
## 2. debug ビルドだけに入れる（仕組みと成果物の検査）
## 3. 既存の基盤を探す（デバッグ・ログ）
## 4. この環境の注意
```

## 3. DOM が無い UI（ネイティブの UI ツールキット）

DOM の無い UI（Compose・SwiftUI など）では、差し込み口の埋め方の型が Web と変わる。

| 差し込み口 | DOM が無い UI での型 |
|---|---|
| `pick` | 名前を付けた部品の矩形を registry に登録し、タップ位置を含む最小の矩形を選ぶ。「親を選ぶ」は次に大きい矩形。どれにも入らなければ画面全体（`kind: page`） |
| `name` | 部品に付ける修飾（例: `fbTarget("画面/部品")`）。既存のテスト用の識別子は書き換えない。入れないビルドでは何もしない形にする |
| `entry` | 画面の隅の小さなボタン・既存の debug 画面の項目。シート・モーダル（別ウィンドウ）の上ではルートのボタンが隠れるので、その中にも入口を置く |
| `transport` | 画面から置き場には書けないので、開発機の HTTP の受け口に submission を送る（`architecture.md` §2 の「別プロセス」） |
| `capture` | 記録の `rect`・`viewport` は論理座標（dp / pt）、画像の px は `min(画面密度, 2)` 倍 |

別ウィンドウ（ダイアログ・ポップアップ）の中は、ルートの registry とオーバーレイが届かず選べないことが多い。選べないものはフレームワークのファイルの検証状況に書く。
