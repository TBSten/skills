# 構成: フィードバックループを回すための部品と通信

どのプラットフォーム・フレームワークでも同じ「何がどこにいて、何を送り合うか」。どの環境で何を使うかは `references/catalog.md`、受け口の参照実装は `references/platforms/receiver-node.md`。

## 1. 部品

```
［画面側］                           ［受け口側］                         ［agent 側］
人 → 入口 → 部品を選ぶ → 材料を集める ─Transport─▶ 受け口 → 組み立て → Sink（置き場）◀── loop（list / read / archive）
     entry   pick・name    collect・logs                    添付 → 文 → redact          Inbox・Archive・添付
             block         capture                                                   ▲
                                                                                     └── review（agent の指摘）・判断の記録
```

| 側 | 部品 | 役目 | 決まり |
|---|---|---|---|
| 画面側 | adapter | 入口・部品の選択・操作を止める・材料（位置・画面・状態・ログ・スクショ）を集めて送る | 差し込み口の定義は `adapter.md`。振る舞いは `ux-to-ai.md` |
| 画面側 → 受け口 | Transport | 材料（`data.md` §4 の送信 body）を受け口へ運び、結果（§4）を返す | 画面側だけで差し替える。受け口の処理は変えない |
| 受け口側 | 受け口 | 材料を受け、`submitFeedback`（添付を保存 → 文を組み立て → redact → 記録を保存）を呼ぶ | 開発時だけ起動・登録する（§6） |
| 受け口側 | Sink | Inbox・Archive・添付置き場を差し替える層 | §3 の契約を守る。差し替えるのは受け口の側だけで、画面側は変えない |
| agent 側 | loop | Inbox の記録を分類し、サブエージェントに対応させ、archive する | archive はオーケストレータだけ |
| agent 側 | Review・判断の記録 | agent の指摘を人に見せ、人の答えを溜めて次の回に照らす | 振る舞いは `ux-to-human.md` |

## 2. 受け口の置き方の型

| 型 | 受け口がいる場所 | Transport | 向く環境の性質 |
|---|---|---|---|
| 別プロセス | 開発機で動く HTTP の受け口（`node` で起動） | HTTP | 画面から開発機のファイルに書けない（ブラウザ・WebView・モバイル） |
| ホストプロセス内 | アプリのホスト側のプロセス（例: デスクトップアプリのメインプロセス） | IPC | 画面とファイルを書ける側が同じアプリの中で分かれている |
| 開発サーバーに統合 | 既存の開発サーバーのプラグイン・統合 | 開発サーバーのメッセージ | 開発サーバーが画面と双方向に通信できる |
| 受け口なし | 無い（人が会話に貼る） | クリップボード | agent が作って人に渡す 1 枚の HTML など、置き場に書けない |

画面で文を組み立てられる環境（JS が動く）は、画面の中で組み立てて HTTP の Sink に送ってもよい。

## 3. Sink の契約

```
Sink { kind, capabilities{put,list,read,archive,doc}
  putAttachments(files[{name,data,mime}], {now}) → { refs{name→参照}, dir, error }  先に呼ぶ。参照が文に書かれる
  putEntry({text, now})        → { id, ref, state:'open', bytes, attempts }         採番して保存（text に関数を渡すと、採番した id を受けて文を作れる）
  list({state:'open'|'archived'|'all'}) → EntryInfo[]
  read(id)                     → { text, ...EntryInfo }
  archive(id, {note?})         → EntryInfo{state:'archived'}                        2 回目は何もしない
  writeDoc(relPath, text)      → void          任意（capabilities.doc）。上書きする文書（メモ）。採番しない・list に出ない
  readDoc(relPath)             → text | null   任意（capabilities.doc）
}
```

守る規則:

1. 採番は `data.md` §3.1（Archive の番号も数える・競合を避ける・上書きしない）。
2. id・名前に人の入力を入れない。
3. スクリーンショットの失敗は投げず、理由を返す（文に「撮れませんでした: …」と出る）。
4. 保存の失敗は理由つきで投げる（画面が吹き出しに出して、モードを続ける）。
5. 記録の保存が失敗したら、先に置いた添付を消す（孤児を残さない）。添付の合計にも上限を置く。
6. 文書（`writeDoc`）のパスは置き場からの相対の正規形（絶対パス・`..`・空・`\`・NUL を拒否）。ファイルではシンボリックリンクで外に出るものも拒否し、tmp に書いて rename する。
7. redact は Sink ではなく組み立ての 1 か所で掛ける。HTTP の受け口は `entries` に来た文にも掛ける。

新しい Sink（Issue トラッカーなど）は、この契約どおりに作り、契約テストに足して通してから使う。契約テストと同梱の Sink は `references/platforms/receiver-node.md`。

## 4. 結果の形

どの Transport も、結果は `{ ok, id, ref, error }`。`ok: false` なら画面は `error` を吹き出しに出してモードを続け、`ok: true` ならモードを終える。非同期で返る Transport（開発サーバーのメッセージなど）は、`requestId` で依頼と結果を対応づけ、時間切れ（約 10 秒）で失敗にする。

## 5. HTTP の受け口の API

| メソッドとパス | 中身 | 使う側 |
|---|---|---|
| `POST /__feedback` | submission（`data.md` §4。画像は base64）→ `submitFeedback` → `{ ok, id, ref, bytes, shots }` | 文を組み立てない画面 |
| `POST /__feedback/attachments` | `{ files:[{name,mime,dataBase64}], now? }` → `{ ok, refs, dir, error }` | HTTP の Sink |
| `POST /__feedback/entries` | `{ text, now? }` → `{ ok, entry }`（受け口でも redact） | HTTP の Sink |
| `GET /__feedback/entries?state=open` | 一覧 | loop（別マシンのとき） |
| `GET /__feedback/entries/:id` | 全文 | loop |
| `POST /__feedback/entries/:id/archive` | `{ note }` | loop |

## 6. 守り

- 受け口は開発時だけ起動・登録する（本番から外す方針は `policies.md` §1）。
- 既定はループバック（`127.0.0.1`）にだけ bind する。ブラウザの Origin は localhost 系だけ許す（ほかは 403）。
- LAN に出す（スマホ実機・別マシン・開発サーバーの `--host`）ときは作業中だけにし、トークン（ヘッダ `x-feedback-token`）を必須にする。起動時に「LAN から書き込める」と警告を 1 行出す。
- 依頼の形・コメントの字数（20,000 字）・全体の大きさ（30MB）・添付の数と大きさを受け口で確かめる。
- 送信先の URL・鍵は開発用のビルド変数（コミットしない）だけに置く。ひな形は URL の既定値を持たない。

## 7. 向きの違う 3 つの流れ

| 向き | 流れ | 振る舞い | 手順 |
|---|---|---|---|
| 人 → agent | フィードバックモード（アプリの上で部品を選んでコメント → Inbox） | `ux-to-ai.md` | `references/workflows/setup.md`・`references/workflows/loop/loop.md` |
| 人 → agent（agent が作った HTML） | 1 枚の HTML の項目にコメントし、まとめてコピーして会話に貼る | `ux-to-ai.md` §4 | `references/frameworks/single-html.md` |
| agent → 人 | Review: agent の指摘を画面の印と popup で見せ、人はボタンで答える | `ux-to-human.md` | `references/workflows/review/review.md` |
| 人の答え → 次の回 | 判断の記録: 「直さない・このまま・後で・方針」を溜め、次の回に照らす | `ux-to-human.md` §7 | `references/workflows/review/decisions.md` |

Review の「直してもらう」は指摘を記録に変える（向きが人 → agent に戻る）。記録を archive すると元の指摘も消える。
