# check-method-level

[English](./check-method-level.md)

**テスト・動作確認の方法がどれくらい強いか**を 9 つの軸で採点し、Verification Score と Level で伝えるスキル。
「unit test を書いた」「画面を目で見た」「コードを読んで大丈夫そうだった」のような検証を同じ物差しで比べられるようにする。

## インストール

```sh
gh skill install tbsten/skills check-method-level
```

## 使い方

次のような場面で AI に頼む (「検証レベルを出して」「なぜテストで見逃した?」など)。

- テスト・動作確認をした後に、その検証がどれくらい信頼できるかを伝える時
- テスト・動作確認の方法を検討・計画し、複数の案を比較する時
- 不具合をなぜ検知できなかったかを説明する時 (どの軸が弱かったかを指摘する)

CLAUDE.md に「テスト・動作確認の際は check-method-level skill で検証方法レベルを伝える」と書いておくと、毎回自動で使われる。

AI は各軸の値を**キーワードで選ぶだけ**で、計算は同梱の Python script が行う。報告には次のような結果が入る。

```text
Method: ViewModel の unit test
Score: 122 out of 197 (62%)
Level: B (S > A > B > C > D > E > -), Scope: unit
Axes: scope=unit env=mock execution=ci evidence=structured oracle=assertion observer=machine coverage=broad repeatability=full
Next: scope→integration, env→test, evidence→render-tree
```

`Next:` は、どの軸を上げると検証が強くなるかを表す。

## 採点の物差し

### 9 つの軸

| 軸 | 何を表すか | 選択肢 (左ほど強い) |
|---|---|---|
| Scope | どの範囲まで実際に通して検証したか | e2e > integration > unit > temporary > static > none |
| Environment | 本番の条件をどこまで再現しているか | real-user > prod-like > test > mock > none |
| Execution | どの程度自動・継続的に実行できるか | ci > automated > manual > none |
| Evidence | 実際のプログラムから何を観測したか | perceived > media > render-tree > structured > text > debugger > source |
| Oracle | 何を基準に正誤を判定したか | formal > property > assertion > spec > comparison > heuristic > none |
| Observer | 誰が判定したか | machine > expert > human > ai-high > ai-standard > ai-light > none |
| Coverage | どれくらい多様な入力・状態を検証したか | exhaustive > systematic > broad > multiple > single > unknown |
| Repeatability | 同じ検証を再現できるか | full > mostly > adhoc > none |
| AI Context Quality | AI が判定する場合に与えた判断材料の十分さ (Observer が AI の時のみ) | full > spec > comparison > result-only > none |

各値の定義は [`check-method-level/references/rubric.md`](./check-method-level/references/rubric.md) を参照。

### コスト

検証方法を検討・計画・比較する時は、スコアとは別にコストも示す (実施後の報告や見逃しの分析では任意)。

| 軸 | 何を表すか | 選択肢 (左ほど安い) |
|---|---|---|
| build-cost | この検証のために新しく用意する必要があるもの | existing > add-case > new-harness > new-environment > external |
| run-cost | 1 回の実行時間 (待ち時間・人の作業時間を含む) | seconds > minutes > tens-of-minutes > hours > days |

コストをスコアに混ぜないのは、「弱い検証」と「強いけど高い検証」を区別できるようにするためである。
構築と実行で軸を分けるのは、CI の E2E (構築が高く実行は安い) と手動 QA (構築が安く実行が高い) のように性質が違うためである。

<details>
<summary>スコア式と、重みを AI に見せない理由</summary>

```text
Verification Score =
    Scope × 20 + Environment × 4 + Execution × 2 + Evidence × 3 + Oracle × 4
  + Observer × 2 + Coverage × 3 + Repeatability × 2 + AI Context Quality
```

- 各選択肢の値は、強い順に並べたとき最後の選択肢を 0 とし、前に行くほど 1 ずつ増える (例: Scope は e2e=5 … none=0)
- Scope を最も重くしている。`E2E > Integration > Unit > Temporary > Static > None` の序列が、他の軸だけでは簡単に逆転しないようにするため
- 到達可能な最大値は 197 (Observer=machine のとき)。AI Context Quality は Observer が AI のときだけ使う軸なので、このとき 0 になる
- Level: S ≥160 / A ≥130 / B ≥100 / C ≥60 / D ≥20 / E >0 / - =0

重み・段階の数値は script ([`scripts/method_level_axes.py`](./check-method-level/scripts/method_level_axes.py)) の中だけに置き、SKILL.md・rubric.md・script の出力には出さない。
重みを知った AI は、点数の大きい軸で、実際より強い値を選びがちになるためである。
このスコア式の説明もスキルのディレクトリの外 (このドキュメント) に置いているので、スキルの実行時に AI が読み込む context には入らない。
重みを変えた場合は、テスト ([`scripts/test_calc_check_method_level.py`](./check-method-level/scripts/test_calc_check_method_level.py)) の期待スコアも更新する。

</details>

## 前提条件・既知の制約

- `python3` (3.9 以上。標準ライブラリのみ使用) が要る
- 金額・保守の手間 (flaky 対応など) はコストの軸に含めていないので、必要なら文章で添える
- script の使い方 (中間の値の指定・`--format=json` など) は [`SKILL.md`](./check-method-level/SKILL.md) を参照
