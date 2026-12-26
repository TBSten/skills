# check-method-level

[日本語](./check-method-level.ja.md)

**Score how strong a testing / verification method is** on 9 axes, and report it as a Verification Score and a Level.
Puts "wrote a unit test", "looked at the screen", and "read the code and it seemed fine" on the same yardstick.

## Install

```sh
gh skill install tbsten/skills check-method-level
```

## Usage

Ask the AI in situations like these ("give me the verification level", "why did the tests miss this?" and so on).

- After testing / manual verification, to tell how trustworthy that verification is
- When planning how to test something and comparing candidate approaches
- When explaining why a bug slipped through (point out which axis was weak)

Adding "report the verification level with the check-method-level skill whenever you test or verify" to your CLAUDE.md makes it run every time.

The AI only **picks a keyword for each axis**; the bundled Python script does the math. The report includes a result like this.

```text
Method: ViewModel unit test
Score: 122 out of 197 (62%)
Level: B (S > A > B > C > D > E > -), Scope: unit
Axes: scope=unit env=mock execution=ci evidence=structured oracle=assertion observer=machine coverage=broad repeatability=full
Next: scope→integration, env→test, evidence→render-tree
```

`Next:` shows which axes to raise to make the verification stronger.

## The yardstick

### The 9 axes

| Axis | What it measures | Choices (stronger to the left) |
|---|---|---|
| Scope | How much of the system was actually exercised | e2e > integration > unit > temporary > static > none |
| Environment | How closely production conditions are reproduced | real-user > prod-like > test > mock > none |
| Execution | How automated / continuous the run is | ci > automated > manual > none |
| Evidence | What was observed from the real program | perceived > media > render-tree > structured > text > debugger > source |
| Oracle | What the result was judged against | formal > property > assertion > spec > comparison > heuristic > none |
| Observer | Who made the judgment | machine > expert > human > ai-high > ai-standard > ai-light > none |
| Coverage | How diverse the inputs / states were | exhaustive > systematic > broad > multiple > single > unknown |
| Repeatability | Whether the verification can be reproduced | full > mostly > adhoc > none |
| AI Context Quality | How much material an AI judge was given (only when Observer is an AI) | full > spec > comparison > result-only > none |

See [`check-method-level/references/rubric.md`](./check-method-level/references/rubric.md) (Japanese) for the definition of each value.

### Cost

When planning or comparing verification methods, report the cost next to the score (optional in post-hoc reports and miss analyses).

| Axis | What it measures | Choices (cheaper to the left) |
|---|---|---|
| build-cost | What must be newly prepared for this verification | existing > add-case > new-harness > new-environment > external |
| run-cost | Time for one run (including waiting and human work) | seconds > minutes > tens-of-minutes > hours > days |

Cost is kept out of the score so that "weak" and "strong but expensive" stay distinguishable.
Building and running are separate axes because they behave differently, as with a CI E2E suite (expensive to build, cheap to run) and manual QA (cheap to build, expensive to run).

<details>
<summary>The score formula, and why the weights are hidden from the AI</summary>

```text
Verification Score =
    Scope × 20 + Environment × 4 + Execution × 2 + Evidence × 3 + Oracle × 4
  + Observer × 2 + Coverage × 3 + Repeatability × 2 + AI Context Quality
```

- In the strong-to-weak list of choices, the last choice is 0 and each earlier choice is 1 higher (e.g. Scope: e2e=5 … none=0)
- Scope is weighted heaviest so that the order `E2E > Integration > Unit > Temporary > Static > None` is not easily overturned by the other axes
- The reachable maximum is 197 (with Observer=machine). AI Context Quality is used only when the Observer is an AI, so it is 0 in that case
- Level: S ≥160 / A ≥130 / B ≥100 / C ≥60 / D ≥20 / E >0 / - =0

Weights and ranks live only inside the script ([`scripts/method_level_axes.py`](./check-method-level/scripts/method_level_axes.py)) and never appear in SKILL.md, rubric.md, or the script output.
An AI that knows the weights tends to pick stronger values than the facts support on the heavily weighted axes.
This formula is documented outside the skill directory (in this document), so it is not in the context the AI loads when the skill runs.
When you change the weights, update the expected scores in the tests ([`scripts/test_calc_check_method_level.py`](./check-method-level/scripts/test_calc_check_method_level.py)) too.

</details>

## Requirements and known limitations

- Requires `python3` (3.9+, standard library only)
- Money and maintenance (e.g. fixing flaky tests) are not cost axes; mention them in prose when they matter
- For how to use the script (in-between values, `--format=json` and so on), see [`SKILL.md`](./check-method-level/SKILL.md)
