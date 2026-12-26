# organize: 散らばった model を `:domain:model` に寄せる

feature・data・ui などのモジュールにある model を洗い出し、業務の型を `:domain:model` に移す。
洗い出しは `scripts/inventory.py`、移動と import の書き換えは `scripts/move_model.py` が行う。AI の仕事は、何を移すかの判断と、移した後の依存・ビルドの調整。
`:domain:model` がまだ無ければ、先に setup モードを行う。

## Step 1: 洗い出す

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/inventory.py --project <ルート> --model <:domain:model の source set>
```

`:domain:model` の外 (テストの source set を除く) にある data class・value class・enum・sealed・data object が 1 行ずつ出る。

| hint | 意味 | 目安 |
|---|---|---|
| `shared` | 他のモジュールからも使われている | 移す候補の筆頭。業務の型なら移す |
| `local` | 自分のモジュールでしか使われていない | 業務の概念 (他の画面でも出てくる言葉) なら移す。そのモジュールの実装の細部なら残す |
| `layer` | 名前が層の言葉で終わる (`Dto` `Entity` `Response` `UiState` `Event` `Args` など) | 残す。中身が業務の型と同じなら、業務の型を `:domain:model` に作り、境界で変換する |

## Step 2: 移すものを決めて、ユーザーに確かめる

一覧を「移す」「残す」「迷う」に分け、理由を 1 行ずつ添えてユーザーに見せる。迷うものはユーザーに決めてもらう。
移し先の package (例: `com.example.domain.model.shop`) も一緒に決める。業務のまとまりごとに分ける。

## Step 3: 移す

移す前に作業ツリーがコミット済みか確かめる (script はファイルを書き換える)。1 ファイルずつ、まず `--dry-run` で書き換わるファイルを見てから実行する。

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/move_model.py --project <ルート> --file <移す .kt> \
  --model <:domain:model の source set> --package <移し先の package> [--dry-run]
```

- ファイルを移し、package 行・import・完全修飾名・同じ package からの参照 (import が無かったもの) を直す
- 1 ファイルに model 以外 (関数・UseCase など) も入っているなら、先に model だけを別ファイルに分けてから移す
- 最終行の JSON を見て、次を直す
  - `modules_without_model_dependency`: そのモジュールの build に `:domain:model` への依存を足す
  - `old_package_dependencies`: 移した model が元のモジュールの型を使っている。`:domain:model` は他のモジュールに依存できないので、その型も移すか、model から外す
- framework の注釈 (`@Serializable` `@Entity` など) が付いていたら、model から外し、元の層に DTO / Entity を残して変換を書く。どちらにするかはユーザーに確かめる

## Step 4: Samples を足し、確かめる

- 移した model の Samples を add-model モードの Step 3〜4 で作る
- 移した model をテストで直接組み立てている所は、`<型名>Samples` の代表値に置き換える (量が多ければ、置き換えるかユーザーに聞く)
- プロジェクト全体をビルド・テストし、review モードの `check.py` で error が 0 件であることを確かめる
- 報告には、移したもの・残したもの (理由付き)・足した依存・ユーザーに決めてもらったことを書く
