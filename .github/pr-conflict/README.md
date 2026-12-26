# pr-conflict

open な PR が base とコンフリクトしたら、その PR の head に commit status `pr-conflict` (failure) を付ける GitHub Actions。AI は呼ばない。

コンフリクトは、main に別の PR が入った瞬間に起きる。そのとき PR 側には何のイベントも来ない。しかもコンフリクトした PR では `pull_request` の CI が走らないので、失敗の通知も出ない。誰かが PR のページを開くまで気づけなかったのを、印で知らせるようにする。

## 仕組み

```
main に push (PR のマージ) ─┐
PR を作る・push する        ├─ scan (AI なし)
PR の base を変える        ─┘    detect.sh      open な PR を全部、手元で merge を試す
                                 set-status.sh  状態が変わった PR にだけ印を書く
                                       │
            PR の head に commit status `pr-conflict` = failure
                                       │
            PR を見ているセッション (Claude の thread など) が CI の失敗として受け取り、直す
```

- **判定**は GitHub の `mergeable` を使わない (計算が遅れて `null` になることがある)。PR の head (`refs/pull/N/head`) と base を fetch し、`git merge-tree --write-tree` で merge を試す。作業ツリーと index には触らない
- **比べる相手**は PR ごとの base。stack した PR (base が別の PR のブランチ) は、親のブランチと比べる
- **印**は状態が変わる PR にだけ書く。何度実行しても同じ結果になり、同じ通知が重ねて出ることもない

| PR の状態 | head に付く `pr-conflict` |
|---|---|
| コンフリクトした | `failure` (「main とコンフリクト (2 files)。main を merge して解消する」) |
| 直して push した | 無し (head が変わるので、新しい head には印が無い) |
| push せずに解消した (base を変えた・main 側が戻った) | `success` で上書き |
| ずっとコンフリクトなし | 無し |

- どの実行も open な PR を全部調べ直す。途中で失敗した実行があっても、次の実行で追いつく
- `pull_request_target` で動かすのは、コンフリクト中の PR でも走らせるため。実行するのは main の script だけで、PR の中身は checkout も実行もしない

| ファイル | 役割 |
|---|---|
| `../workflows/pr-conflict.yml` | workflow (main への push・PR の作成 / push / base の変更・手動) |
| `../../scripts/pr-conflict/detect.sh` | open な PR のコンフリクトを調べて JSON で出す (読むだけ) |
| `../../scripts/pr-conflict/set-status.sh` | detect.sh の結果から印を付ける / 外す |
| `../../scripts/pr-conflict/check/run.sh` | 上の 2 つのテスト (手元に作った git リポジトリと偽の `gh` を使う) |

各 script は `--help` で usage を表示する。依存: `bash` / `git` 2.38 以上 / `gh` (REST の `gh api` だけを使う) / `jq`。

## 自分の PR に印が付いたら

PR を持っている人 (セッション) が直す。ユーザーに確認を求めない。

```sh
git fetch origin main
git merge origin/main      # rebase と force push はしない (レビュー済みの commit と、他のセッションの push を消さないため)
# コンフリクトを解消する (下の「生成物」を先に読む)
git add <直したファイル>
git commit --no-edit
git push                   # head が変わり、印の無い状態に戻る。pull_request の CI がここから走る
```

push したら CI が通るまで見届ける。コンフリクトしていた間は CI が 1 回も走っていないので、ここで初めて落ちることがある。

### 生成物がコンフリクトしたら

`.claude-plugin/marketplace.json` と `skills/dev-kotlin-android-app/assets/catalog.json` は生成物なので、手で混ぜない。base 側の版に戻してから作り直す。

```sh
git checkout origin/main -- .claude-plugin/marketplace.json skills/dev-kotlin-android-app/assets/catalog.json
# SKILL.md など SSoT 側のコンフリクトを先に解消してから
scripts/marketplace/generate.sh
git add .claude-plugin/marketplace.json skills/dev-kotlin-android-app/assets/catalog.json
```

コンフリクトの印 (`<<<<<<<`) が残ったまま `generate.sh` を回すと、前の `catalog.json` を読めずに止まる。先に base 側の版に戻すのはそのため。

## 必要な設定

無い。workflow の `GITHUB_TOKEN` (`statuses: write`) だけで動く。

## 手動で調べる

Actions タブ > pr-conflict > Run workflow。または:

```sh
gh workflow run pr-conflict.yml
```

手元で今の状況だけを見る (何も書き換えない):

```sh
scripts/pr-conflict/detect.sh | jq -c '.[] | {number, conflict, files, status}'
scripts/pr-conflict/detect.sh | scripts/pr-conflict/set-status.sh --dry-run   # 印をどう変えるかだけを見る
```

`detect.sh` の `status.created_at` は、印が付いた時刻。「コンフリクトしたまま長く放置されている PR」を拾うのに使える。印が付いても誰にも直されない PR (PR を見ているセッションがいない・bot が作った PR など) は、`detect.sh` を定期的に回して拾う。

## 変えたとき

`scripts/pr-conflict/` を変えたら `scripts/pr-conflict/check/run.sh` を通す (CI は `.github/workflows/pr-conflict-check.yml`)。

## 見ていないもの

- base が main でも open な PR のブランチでもないブランチに push されたとき、その base を向く PR は次の実行まで調べ直されない
- コンフリクトは無いが base より遅れている PR は、そのままにする (自動で base を取り込まない)
