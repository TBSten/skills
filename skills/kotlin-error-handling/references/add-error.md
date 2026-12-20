# add-error: AppError に種類を足す

`AppError` にサブクラスを足し、例外からの変換・テストまでそろえる。

## Step 1: 本当に足すか決める

`${CLAUDE_SKILL_DIR}/references/conventions.md` の「1. AppError」を読み、既存の種類で表せないかを先に確かめる。
UI での見せ方・リトライの要否・報告の要否のどれかが既存と違うときだけ足す。違いが無ければ既存を使うようユーザーに伝えて終える。

## Step 2: カテゴリとコードを決める

カテゴリは 1xxx=ネットワーク・通信 / 2xxx=認証・認可 / 3xxx=データ / 9xxx=その他。どれにも当たらないなら新しい桁 (4〜8) を使ってよいが、ユーザーに確認する。
コードは script で決める。script を読解・書き換え・再実装せず、そのまま実行する。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/error_codes.py <AppError.kt のパス> --category <カテゴリの数字>
```

最終行の `NEXT <コード>` を使う。終了 1 はコードの重複などで、stderr の `FIX:` に従う。

## Step 3: 足す

1. `AppError.kt` の該当カテゴリの並びに、KDoc 付きでサブクラスを足す。一時的な失敗なら `shouldAutoRetry` を true にする
2. 例外から変換されるもの (特定のステータスコード・例外型) なら、`toAppError()` の `when` に分岐を足す。より広い型 (`IOException` など) の分岐より前に置く
3. `AppError` の種類で UI の文言やアイコンを出し分けている箇所 (`when (error)` など) があれば、そこにも足す。sealed の `when` に `else` があってコンパイルで気づけない箇所は grep で探す

## Step 4: 確かめる

- `toAppError()` に分岐を足したら、その例外が新しい種類に変換されるテストを足す
- ビルドとテストを実行する
- 報告には、足した種類・コード・`shouldAutoRetry`・変換元・直した出し分け箇所を書く
