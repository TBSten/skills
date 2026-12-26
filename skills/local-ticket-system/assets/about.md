# .local/ticket — チケット管理ルール

このディレクトリでは、プロジェクトのタスク・バグ・チャプターを Markdown ファイルで管理する。

## ディレクトリ構成

```
.local/ticket/
  about.md                # 本ファイル（運用ルール）
  task-0xx-template.md    # タスクチケットテンプレート
  bug-0xx-template.md     # バグチケットテンプレート
  chapter-template.md     # チャプターテンプレート
  task-xxx-*.md           # 作業中のタスクチケット
  bug-xxx-*.md            # 作業中のバグチケット
  chapter-*.md            # チャプター（複数チケットの上位概念）
  done/                   # 完了済みチケット（実装完了・commit 済み）
  closed/                 # クローズ済みチケット（動作確認・検証済み）
  archived/               # アーカイブ済みチャプター
  deferred/               # 後回しチケット（意図的に将来に先送り）
```

## チケット種別

| 種別 | 用途 | 命名規則 |
|------|------|----------|
| task | 1つの作業単位 | `task-{連番3桁}-{slug}.md` |
| bug | 不具合の記録と修正 | `bug-{連番3桁}-{slug}.md` |
| chapter | 複数の task/bug をまとめる上位概念 | `chapter-{slug}.md` |

## task / bug のライフサイクル

1. **作成**: `ticket/` 直下に `task-xxx-*.md` または `bug-xxx-*.md` を作成
2. **作業中**: チケット内のチェックリストを消化しながら実装を進める
3. **done**: 実装・commit が完了したら `done/` へ移動
4. **closed**: 動作確認等が完了したら `closed/` へ移動
5. **deferred**: 意図的に後回しにするときは `deferred/` へ移動（再着手の意図あり）

## chapter のライフサイクル

1. **作成**: `ticket/` 直下に `chapter-*.md` を作成
2. **検討中**: スコープや検討事項を詰めていく
3. **分割**: task / bug チケットに分割する
4. **archived**: 全ての子チケットが完了したら `archived/` へ移動
5. **deferred**: 着手を先送りにするときは `deferred/` へ移動

chapter は done/closed には移動しない。

## deferred/ のルール

`deferred/` は「今のフェーズでは着手しないが、将来再着手する可能性がある」チケット・チャプターの置き場。`done/` / `closed/` / `archived/` とは異なり、完了を意味しない。

`move-ticket.sh <ticket> deferred` が移動前にチケット末尾へ以下の雛形を追記する。移動後に `TODO:` の部分を実際の内容に書き換える (自分で同じ行を追記しない):

```markdown
**Deferred 理由**: <なぜ後回しにするか>
**再起票 trigger**: <どういう条件で再着手するか>
**Deferred 日付**: YYYY-MM-DD
```

再着手するときは `deferred/` から `ticket/` 直下に戻す。

## 命名規則

- タスク: `task-{連番3桁}-{slug}.md` (例: `task-016-publish.md`)
- バグ: `bug-{連番3桁}-{slug}.md` (例: `bug-001-login-error.md`)
- チャプター: `chapter-{slug}.md` (例: `chapter-multi-tenant.md`)

## チケットの構成 (テンプレート)

各タスク・バグチケットは以下のセクションで構成される:

```markdown
# {絵文字} タイトル

概要説明

## 検証方法

動作確認の手順・コマンド

## チェックリスト

- [ ] 実装タスク ...
- [ ] 不要ファイルの削除
- [ ] 検証（検証方法セクションの項目を実施）
- [ ] セルフレビュー
- [ ] commit
- [ ] このチケットを done/ に移動
```

`{絵文字}` は内容を表す絵文字を 1 つ選ぶ（例: `🗑️ 不要なコード削除`、`✨ ログイン機能の追加`、`🐛 null pointer in user lookup`）。

## 注意事項

- `.local/` ディレクトリは Git の管理対象外（`.gitignore` に追加）
- チェックリスト末尾の共通項目（不要ファイル削除、検証、セルフレビュー、commit、done 移動）は必ず含める
- チケットタイトル先頭には内容を表す絵文字 prefix を付ける（種別: task / bug / chapter すべて）
