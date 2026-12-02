# setup: アプリにフィードバックモードを入れる

**読むのはこのファイルと、選んだ環境の platform のファイル 1 枚・フレームワークのファイル 1 枚だけ**（`references/catalog.md` §1 の表）。考え方（`references/concepts/`）は、手順の中で指したところだけ読む。

> 導入先のコードを変えるので、§1 の手順 1〜3 で作る plan（debug 限定の方法・環境・Sink・optional の選択）を、書き込む前に人に示して承認を取る。

## 1. 手順

1. **調べる**: アプリの種類と UI 層（DOM の有無）・ビルドの種類（debug / release、環境変数）・テストと確認のコマンド・ヘッドレスで動かす方法・正本 docs（README・`CLAUDE.md`）・`.gitignore`・置き場になりそうな場所。`scripts/detect.sh` の出力の「5. 既存のデバッグ基盤」「6. 既存のログ基盤」も見る。
2. **plan を作る**（ここまで書き込まない）:
   - **環境**: `references/catalog.md` §1 から行を選び、platform とフレームワークのファイルを読む。無ければ `references/concepts/adapter.md` §2 の手順で作る。
   - **既存のデバッグ基盤**（`references/concepts/policies.md` §2）: あれば入口と本番除外をそれに乗せる。
   - **debug 限定**（`references/concepts/policies.md` §1・platform とフレームワークのファイルの「本番から外す」）: どのビルドに入れるか・どう外すか・外すものの一覧・検査のコマンド。
   - **保存方法**（`references/concepts/policies.md` §4）: 人に選んでもらう。決めずに既定で進めない。
   - **optional**: `references/concepts/ux-to-ai.md` §2 から入れるものを選ぶ（迷ったら O1 スクリーンショットだけ。ひな形の有無は `references/catalog.md` §2）。
   - **ログ**（`references/concepts/policies.md` §3）: 既存の基盤を読むか、差し込み口だけ置くか。
   - 決めたことを、下の形で 1 画面にまとめて人に示す（コードはまだ書かない）。

     | 項目 | 書くこと |
     |---|---|
     | 環境 | 選んだ platform・フレームワークと、そのファイルの検証状況 |
     | 入口 | 既存のデバッグ基盤があれば、その基盤に足す 1 項目だけ（ホットキー・FAB は足さない）。無ければ新しく作る入口 |
     | 本番から外す | ビルド時に消す方法・実行時の保険・本番の成果物を検査するコマンドと CI。既存の基盤に乗るなら「その基盤が本当に外れているかを最初に確かめる」 |
     | 保存方法 | `references/concepts/policies.md` §4 の問いへの答え（人が選ぶ。分かるまでは推奨を示して聞く） |
     | ログ | 何を `getRecentLogs` で読むか。**ログ基盤の変更・拡充は別タスクにする**と書く |
     | 部品の名前 | どこから `data-fb` などを付けるか |
     | optional | 入れる機能（`references/concepts/ux-to-ai.md` §2 の番号） |
     | 変えるファイル | 導入先で足す・変えるファイルの一覧 |
     | 確認したいこと | 人に決めてもらうこと（保存方法と、ほかに 1〜2 個） |
3. **承認をもらう**。保存方法の答えもここでもらう（`references/concepts/policies.md` §4）。
4. **受け口側を置く**: 受け口の型（`references/catalog.md` §3）に合わせて `references/platforms/receiver-node.md` §1 の手順でコアを置き、テストが通ることを確かめる。
5. **画面側を置く**: フレームワークのファイルの「差し込み口」の表どおりに、ひな形をコピーして埋める（受け口・画面側・`entry`・`collect`・`transport`・`pointer`）。送信先の URL・鍵は開発用のビルド変数から渡す（既定値を持たない）。保存方法の答えは `references/catalog.md` §3 の「設定の渡し方」に写す。
6. **部品に名前を付ける**: 主な 20〜30 箇所から付け始め、以後フィードバックが来た部品から増やす（`references/concepts/ux-to-ai.md` R5）。
7. **ログを繋ぐ**: `getRecentLogs` を既存の基盤に繋ぐ（`references/concepts/policies.md` §3）。
8. **確かめる**（ヘッドレス・偽データ・一時ディレクトリ）: 入る → 部品にホバー（タップ）→ 選ぶ → 書く → 送る → Inbox に記録ができる → 下の要素にクリックが届いていない → 出る。スクショを入れたなら、枠と切り抜きが合っているか、撮れないときに理由が出るか。**本番ビルドを作って検査 script（`references/catalog.md` §4）で何も残っていないこと**を確かめる。
9. **loop 側を置く**: `references/workflows/loop/loop.md` §0 の置き換え表を導入先の値（保存方法の答えを含む）で埋め、導入先の運用 docs（または `.claude/skills/feedback-loop` 相当）にする。`CLAUDE.md` に「置き場の場所・オーケストレータは受付だけ・対応はサブエージェント」を 1〜2 行足す。
10. **試しに 1 件通す**: 実際に 1 件送り、loop の手順で対応して archive まで通す。
11. **正本 docs に書く**: 入り方・節と既定・保存方法の答え（置き場・添付・git・形式）と変え方・名前の規則・debug 限定にした方法と検査コマンド・既知の制約。

## 2. チェックリスト

- [ ] 本番の成果物にコード・UI・送信先・依存・権限が無いことを検査 script と目視（権限・依存の宣言）で確かめ、CI に入れた
- [ ] 送信先の URL・鍵・`FEEDBACK_TOKEN` は開発用の設定にだけあり、コミットしておらず、本番の設定・CI の本番ジョブに渡っていない
- [ ] 既存のデバッグ基盤を探した。あればその入口と本番除外に乗せ、その基盤が本当に本番から外れていることを確かめた
- [ ] ログは別タスクにした（`getRecentLogs` で読むだけ）
- [ ] `references/concepts/ux-to-ai.md` の必須（R1〜R11）を満たした。選んだ optional が動く
- [ ] 保存方法（`references/concepts/policies.md` §4）を人に選んでもらい、設定・loop の値・正本 docs に写した
- [ ] Sink の契約テストが通る（`copy-core.sh` の結果、TS なら vitest）
- [ ] 受け口が localhost 以外から書き込めない（LAN に出すときは作業中だけ + トークン）
- [ ] 記録を schema 1 にしたなら、loop が旧形も読めるようにした
- [ ] メモを作ったなら、loop がメモを読むだけ（書き換えない）ように loop の入口に書いた
- [ ] loop 側: 置き場の場所・確認コマンド・禁止事項を埋めた。1 件を archive まで通した
