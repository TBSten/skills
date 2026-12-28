# review: domain model の規約を検査する

`scripts/check.py` で機械的に決まる違反を探し、残りは `references/conventions.md` を基準に読んで指摘する。
置き場所は `.claude/rules/kotlin-domain-model.md` の「配置先」に書いてある。

## Step 1: script を実行する

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/check.py --project <ルート> --model <:domain:model の source set> --testing <testing の source set>
```

| ID | 重さ | 何を見るか | 直し方 |
|---|---|---|---|
| `missing-samples` | error | model に `<型名>Samples` が無い | add-model モードの Step 3〜4 |
| `samples-not-arb-factory` | error | Samples が `ArbFactory` を実装していない | `ArbFactory<型>` を実装し `arbFactory()` を書く |
| `samples-without-basic` | error | enum 以外の Samples に `basic` が無い | 1 つ目の代表値を `basic` にする |
| `arb-missing-parameter` | warning | 手書きの `arbFactory()` がプロパティを `Arb` から作っていない (既定値のまま固定される) | その引数を `Arb` から作る。KSP を使うなら `@GenerateArb` に切り替えると漏れない |
| `forbidden-import` | error | `:domain:model` が Android・Ktor・DI・DB などを import している | その型を元の層に戻すか、model から外す |
| `model-project-dependency` | error | `:domain:model` の build が他のプロジェクトモジュールに依存している | 依存の向きを逆にするか、依存先の型を `:domain:model` に移す (organize モード) |

最終行が `OK kotlin-domain-model-check findings=<n> errors=<n>`。error があると終了 1。

## Step 2: 読んで指摘する

script では見られない次を、`references/conventions.md` を基準に見る。

- feature・data に業務の型が残っていないか (気になれば organize モードの `inventory.py` を回す)
- 意味のある値が `String` / `Int` のまま渡されていないか (`value class` にする)
- 代表値が `basic` の差分で書かれ、名前が値の特徴を表しているか。テスト・Preview・Stub が model をその場で組み立てていないか
- 自分自身を含む型の `Arb` が深さを抑えているか

指摘には ID (script の ID か、規約の節番号) を付ける。差分が対象なら、差分で足した・変えた所だけを指摘する。
