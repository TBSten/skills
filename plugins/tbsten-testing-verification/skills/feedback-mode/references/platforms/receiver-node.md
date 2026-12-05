# 受け口側: 開発機の Node

`concepts/architecture.md` の受け口と Sink を、開発機の Node（18 以上）で動かす参照実装。アプリのプラットフォームに関係なく同じものを使う（HTTP の受け口なら Web・WebView・モバイル・デスクトップのどれからでも届く）。ホストプロセス内・開発サーバーに統合する型も、組み立てと Sink はここのコードを import して使う。

## 1. 置く

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/copy-core.sh" <導入先の dev 専用ディレクトリ>
```

`assets/templates/platforms/receiver-node/` を導入先にコピーし、`node --test` が通ることを確かめる（36 件 + 1 件 skip）。script は読解・書き換え・再実装せず、そのまま実行する。既存ファイルがあれば中断するので、上書きは `--force`。TypeScript の導入先は `assets/templates/platforms/receiver-node-ts/`（型付きの Sink と vitest の契約テスト 32 件）を手でコピーしてもよい。

## 2. 中身

| ファイル | 中身 |
|---|---|
| `core/feedback-core.mjs` | Sink の契約（JSDoc）・`submitFeedback`・採番・redact・記録の組み立て（`buildFeedbackMarkdown`） |
| `core/feedback-dev-server.mjs` | HTTP の受け口（`concepts/architecture.md` §5 の API）。`createHandler({ sink })` に別の Sink を渡せる |
| `core/file-sink.mjs`・`core-ts/file-sink.ts` | ローカルのファイル（既定）。`<root>/<dir>/yymmdd-xx.md`・`<dir>/archived/`・添付は `attachDir/<日時>/`（TS 版は `<dir>/attachments/`）。`archive` は rename + 対応メモ |
| `core/memory-sink.mjs`・`core-ts/memory-sink.ts` | メモリ。テスト・モックアップ用。契約テストの基準 |
| `core/http-sink.mjs` | HTTP。別マシンの受け口に送る・読む・閉じる。画面で文を組み立てられる環境向け |
| `core/sink-contract.test.mjs`・`core-ts/sink-contract.test.ts` | 契約テスト（JS はメモリ・ファイル・HTTP、TS はメモリ・ファイル）。新しい Sink を作ったらここに足して通す |
| `core-ts/sink-types.ts` | 契約の型（TS） |

## 3. HTTP の受け口の設定

環境変数で渡す。起動コマンド（`package.json` の script など）に書く。

| 変数 | 既定 | 中身 |
|---|---|---|
| `FEEDBACK_REPO_ROOT` | カレント | 置き場のルート |
| `FEEDBACK_DIR` | `feedback` | Inbox（Archive は `<Inbox>/archived/`） |
| `FEEDBACK_ATTACH_DIR` | `.local/tmp/feedback` | 添付 |
| `FEEDBACK_SCHEMA` | 1 | 記録の形。旧形（frontmatter なし）にしたいときだけ `0` |
| `FEEDBACK_HOST` | `127.0.0.1` | bind 先。LAN に出すときだけ変える（`concepts/architecture.md` §6） |
| `FEEDBACK_PORT` | `7373` | ポート |
| `FEEDBACK_TOKEN` | なし | LAN に出すときに必須にするトークン |

自前の置き場は `createHandler({ sink })` に渡す。

## 4. Node が無い受け口

組み立てを Node で動かせない受け口（Rust など）は、`concepts/data.md` §3.1 と `concepts/architecture.md` §3 の規則を移植し、契約テストと同じ内容のテストを書く。
