# PreviewRoot の setup

`PreviewRoot` 一式 (kit) をプロジェクトに入れる・種別の tier を足す・kit の更新を取り込むときの手順。レビューのときは読まない。

script を読解・書き換え・再実装せず、そのまま実行する。

## Step 1: プロジェクトを調べる

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/preview_root.py scan <プロジェクトのルート>
```

出力の読み方は次のとおり。

| 行 | 意味 |
|---|---|
| `material:` | パネルを Material 2 / 3 のどちらで作るか。import の数で決まる |
| `installed:` | 既に入っている場所と tier。`no` なら未導入 |
| `tier N …: M parameters` | プロジェクトの Composable (Preview を除く) の引数のうち、その tier の種別で渡せるものの数と内訳 |
| `recommended tier:` | 1 件以上使われている tier のうち最大のもの。`not counted` の型 (`Modifier`) は数えない |
| `recommended dest:` | 置き場所。入っていればその場所、無ければテーマの隣の `preview/` (`ui/theme/AppTheme.kt` → `ui/preview/`)。テーマが 0 個か複数なら `none` |
| `no kind` | どの tier にも種別が無い型。Step 5 で扱う |

## Step 2: 入れる範囲を決める

- tier は `recommended tier` を基準にする。その tier の型と件数を根拠としてユーザーに示し、確認してから入れる。ユーザーが tier を指定していればそれに従う。確認できない場面 (ユーザーが不在) では推奨の tier で進め、選ばなかった tier と後から足す方法 (`--tier` を上げて再実行) を報告に書く
- 置き場所は `recommended dest` を使い、`--dest` を渡さない。`none` のときだけ、Preview を書くすべての module から見える UI の共通 module に `preview` パッケージを決めて `--dest` で渡す。source set は `main` (KMP なら `commonMain`、Android だけで使うなら `androidMain`) にする
- テーマは script がプロジェクトから 1 つ見つける。複数あるときは、アプリが実際に当てているものを `--theme` で渡す

## Step 3: 入れる

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/preview_root.py install --project <プロジェクトのルート> [--tier <N>]
```

- `--dest` を省くと `recommended dest` に入る。`recommended dest` が `none` のときは `--dest <置き場所>` を足す

- `--tier` を省くと `recommended tier` で入る。package・テーマ・Material の版・Android かどうかは script が決め、最終行の `OK preview-root-install: …` に出す
- 終了コード 2 のときは、stderr に渡すべき引数 (`--package` / `--theme` / `--material`) が出る。それを足して再実行する
- 再実行しても壊れない。既にある同じ内容のファイルは触らず、tier を上げれば足りない種別だけが足される
- `KEEP <ファイル>` は、プロジェクトで編集されたか、kit が更新されて中身が違うファイル。上書きしない。差分を読み、kit の更新を取り込みたいファイルだけ内容を確かめてから `--force` で上書きするか、手で取り込む。`ProjectPreviewEnvironments.kt` はプロジェクトが編集するファイルなので上書きしない
- 何が起きるかだけ見たいときは `--dry-run` を付ける

## Step 4: コンパイルして確かめる

置いた module の Kotlin のコンパイル task を実行する (例: `./gradlew :app:compileDebugKotlin`)。Gradle wrapper・Android SDK が無いなどで実行できなければ、直そうとせず、実行できなかったことと理由を報告に書く。エラーが出たら次を確かめる。

| エラー | 直し方 |
|---|---|
| `PreviewParameterProvider` が解決できない | module に `ui-tooling-preview` の依存を足す。KMP の `commonMain` で package が違うときは `NamedPreviewParameterProvider.kt` の import をプロジェクトのものに直す |
| テーマの呼び出しが合わない | テーマに必須の引数がある。`PreviewRoot.kt` のテーマの呼び出しに引数を足す |
| `material` / `material3` が解決できない | その module が依存している版を `--material` で渡して `--force` で入れ直す |
| 既存の `PreviewRoot` や `stringParameter` と名前がぶつかる | 既存のものを残すか置き換えるかをユーザーに確認する。置き換えるなら既存の Preview の書き換えも必要になる |

## Step 5: 種別が無い型を扱う

`no kind` に出た型のうち、Preview で値を変えて見たくなるもの (UI の状態・ドメインの型・画像など) を選ぶ。2 回以上出る型は `references/preview-root/add-parameter.md` に従って種別を足すことを提案する。1 回だけの型は、Preview を書くときに `choiceParameter` で渡せば足りる。

## Step 6: 報告する

kit を置くだけで、既存の Composable や Preview は書き換えない・足さない。Preview を書くのは、ユーザーに頼まれたときだけ。

次を書く。

- 入れた場所・package・テーマ・Material の版・tier (`OK preview-root-install` の行のとおり)
- 入れなかった tier と、その理由 (`OK preview-root-install` の `skipped_tiers=` の tier。使われている型が無い) と、足す方法 (`--tier` を上げて再実行)
- コンパイルの結果
- `KEEP` になったファイルと、種別を足す候補の型
- 使い方の入口: Preview を `= PreviewRoot { }` で包み、引数を `stringParameter(default = ...)` などで渡すと、interactive preview の下のパネルから変えられる
