# adapter: 環境ごとに差し替える部分

フィードバックモードのうち、環境（Web・デスクトップ・モバイル…）で変わるのは画面側の下の **差し込み口** だけ。受け口・Sink・記録の形（`architecture.md`・`data.md`）は共通のまま使う。adapter のファイルは、この表の各行をその環境でどう埋めるかだけを書く。どの環境に adapter があるかは `references/catalog.md` §1。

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

1. いちばん近い adapter を土台にする（`references/catalog.md` §1。DOM がある → dom、WebView + 別言語の本体 → tauri（受け口は HTTP の別プロセス）、DOM が無いがタッチ → `setup/mobile/common.md` と android（Compose）/ ios（SwiftUI））。
2. §1 の表を 1 行ずつ埋める。分からない行は「無し」でよい（`capture`・`logs` は省略できる。記録に「撮っていません」「ログ: 0 件」と出る）。
3. 受け口は `architecture.md` §2 の型から選ぶ。組み立てを JS で書けるなら `submitFeedback` + 好きな Sink、書けないなら HTTP の受け口に submission を送る（`references/platforms/receiver-node.md`）。
4. **実際に動かして確かめる**（`references/setup/setup.md` 手順 8 と本番の成果物の検査）。skill に取り込むのは確かめたものだけ。
5. `setup/<分類>/<環境>.md` を、下の形で足し、`references/catalog.md` に行を足す（skill に取り込むなら contribute-skill の手順で）。

```markdown
# <環境>
検証状況: <何の版で・どう動かして・何を確かめたか を 1〜2 行>
ひな形: `assets/templates/adapters/<分類>/<環境>/`（無ければ「無い」）

## 差し込み口
| 差し込み口 | この環境での埋め方 |
（concepts/adapter.md §1 の行のうち、変わるものだけ）

## 本番から外す
## この環境の注意
```
