# `ktlint-editorconfig` を入れる

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/setup_report.py apply <プロジェクトのルート> ktlint-editorconfig
```

- プロジェクト直下の `.editorconfig` に、ルール `ktlint-editorconfig` の設定のうち無いものだけを足す。ファイルが無ければ作る。もう一度実行しても何も変わらない
- 既にある設定は、値が違っていても書き換えない。プロジェクトが決めた値として扱う
- 最終行 `OK setup-apply: item=ktlint-editorconfig added=<足した数> …` を確かめる
- プロジェクトに ktlint があれば、ktlint の検査 task を実行し、新しく出た指摘の数を報告に書く。指摘の修正は、ユーザーが求めたときだけ行う
