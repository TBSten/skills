#!/usr/bin/env bash
# conformance.sh: ワークフロー CLI が references/spec/workflow-cli.md の MUST を守っているかを外から確かめる。
# 言語に依らない (CLI を実行して、終了コード・出力・.wf/ の記録を見る)。agent は呼ばず fixture で答える。
#
#   conformance.sh --skill-dir DIR --cmd 'CMD' --fixtures FIXTURE_DIR [--entry FILE] [--fail-step ID] [--args 'ARGS']
#     --skill-dir  生成した skill のディレクトリ (SKILL.md がある)
#     --cmd        ワークフローを実行するコマンド (例: 'python3 .claude/skills/x/scripts/x.py')
#     --fixtures   聞く工程ごとの答えの例 <質問 ID>.json を置いたディレクトリ
#     --entry      エントリーポイントのファイル (省略時は --cmd の中のファイルから選ぶ)
#     --fail-step  失敗を注入する工程 ID (省略時は通し実行で最初に動いた工程)
#     --args       毎回付けるワークフロー固有の引数 (例: '--dry-run')
# カレントディレクトリでワークフローを実行する。副作用のある工程は --args で止める。
set -euo pipefail

skill_dir="" cmd="" fixtures="" entry="" fail_step="" extra=""
while [ $# -gt 0 ]; do
  case "$1" in
    --skill-dir) shift; skill_dir="${1:-}" ;;
    --cmd) shift; cmd="${1:-}" ;;
    --fixtures) shift; fixtures="${1:-}" ;;
    --entry) shift; entry="${1:-}" ;;
    --fail-step) shift; fail_step="${1:-}" ;;
    --args) shift; extra="${1:-}" ;;
    -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "ERROR: 知らない引数: $1 (--help で使い方を見る)" >&2; exit 2 ;;
  esac
  shift
done
if [ -z "$skill_dir" ] || [ -z "$cmd" ] || [ -z "$fixtures" ]; then
  echo "ERROR: --skill-dir・--cmd・--fixtures を指定する (--help で使い方を見る)" >&2; exit 2
fi
if [ ! -d "$fixtures" ]; then echo "ERROR: --fixtures のディレクトリが無い: $fixtures" >&2; exit 2; fi
command -v jq >/dev/null || { echo "ERROR: jq が要る" >&2; exit 2; }
fixtures=$(cd "$fixtures" && pwd)
if [ -z "$entry" ]; then
  for tok in $cmd; do
    t="${tok//\$\{CLAUDE_SKILL_DIR\}/$skill_dir}"
    if [ -f "$t" ]; then entry="$t"; fi
  done
fi

TMP=$(mktemp -d)
trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "$TMP"' EXIT
pass=0 fail=0 warns=0
ok()   { echo "ok   $1"; pass=$((pass + 1)); }
ng()   { echo "NG   $1"; [ -n "${2:-}" ] && echo "     $2"; fail=$((fail + 1)); }
warn() { echo "WARN $1"; warns=$((warns + 1)); }

# wf NAME [env...] -- [args...]: 素の環境でワークフローを実行し、終了コードを RC に入れる
wf() {
  local name="$1"; shift
  local -a envs=()
  while [ $# -gt 0 ] && [ "$1" != "--" ]; do envs+=("$1"); shift; done
  shift || true
  RC=0
  env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID -u WF_ASK_COMMAND -u WF_FAIL_STEP -u WF_CONTEXT_FILE \
    WF_STATE_DIR="$TMP/$name.state" WF_ASK_POLL_INTERVAL=1 ${envs[@]+"${envs[@]}"} \
    bash -c "$cmd $extra \"\$@\"" _ "$@" </dev/null >"$TMP/$name.out" 2>"$TMP/$name.err" || RC=$?
}
last_err() { tail -n 3 "$TMP/$1.err" | tr '\n' ' '; }

# ---- SKILL.md とエントリーポイント ----
skill_md="$skill_dir/SKILL.md"
if [ -f "$skill_md" ] && head -n1 "$skill_md" | grep -qx -- '---' && grep -q '^name:' "$skill_md" && grep -q '^description:' "$skill_md"; then
  ok "SKILL.md に frontmatter (name・description) がある"
else
  ng "SKILL.md に frontmatter (name・description) がある" "$skill_md を skill-creator の形にする"
fi
if grep -q -- '--ask-command' "$skill_md" 2>/dev/null && grep -qE '^\| *5 *\|' "$skill_md" 2>/dev/null; then
  ok "SKILL.md に --ask-command の渡し方と終了コード 5 の扱いがある"
else
  ng "SKILL.md に --ask-command の渡し方と終了コード 5 の扱いがある" "scaffold.sh が足す「実行」の節を残す (仕様 §12)"
fi
flow=""
if [ -z "$entry" ] || [ ! -f "$entry" ]; then
  ng "エントリーポイントのファイルが見つかる" "--entry で指定する"
else
  flow=$(sed -n '/flow:begin/,/flow:end/p' "$entry")
  if [ -n "$flow" ]; then ok "エントリーポイントに flow:begin〜flow:end のフローがある"; else ng "エントリーポイントに flow:begin〜flow:end のフローがある" "$entry で、工程を呼ぶ行を flow:begin の行と flow:end の行で挟む (仕様 §3)"; fi
  # フローの中の、コメントでも空行でもない行 (= 実際に工程を呼ぶ行)
  flow_code=$(sed '1d;$d' <<<"$flow" | grep -vE '^[[:space:]]*(#|//|$)' || true)
  if [ -n "$flow" ] && [ -n "$flow_code" ]; then ok "フローが本体そのもの (工程を呼ぶ行) で書かれている"
  elif [ -n "$flow" ]; then ng "フローが本体そのもの (工程を呼ぶ行) で書かれている" "flow:begin〜flow:end がコメントの図だけになっている。図と本体で流れを 2 回書かず、工程を呼ぶ行そのものを挟む (仕様 §3)"; fi
  flow_detail=$(grep -nE -- '--desc|--param|--pattern|desc[=:]|params[=:]' <<<"$flow_code" || true)
  if [ -n "$flow_detail" ]; then warn "フローの行に工程の説明や params がある。1 行 1 工程にし、説明と params は steps/ の工程のファイルに置く (仕様 §3): $(head -n1 <<<"$flow_detail")"; fi
  body_lines=$(sed '/flow:begin/,/flow:end/d' "$entry" | grep -cv '^[[:space:]]*$' || true)
  if [ "$body_lines" -gt 80 ]; then warn "エントリーポイントがフロー図を除いて $body_lines 行ある。工程の中身や util は steps/ に移す (仕様 §3)"; fi
fi

# ---- 引数 ----
wf help -- --help
if [ "$RC" = 0 ] && [ -s "$TMP/help.out" ]; then ok "--help が使い方を stdout に出して 0 で終わる"; else ng "--help が使い方を stdout に出して 0 で終わる" "exit $RC"; fi
wf badarg -- --no-such-option-for-conformance
if [ "$RC" = 2 ]; then ok "知らない引数で 2 で終わる"; else ng "知らない引数で 2 で終わる" "exit $RC"; fi
wf presets -- --list-presets
if [ "$RC" = 0 ] && grep -qF '{CLAUDE_DEFAULT}' "$TMP/presets.out"; then ok "--list-presets がプリセットを出して 0 で終わる"; else ng "--list-presets がプリセットを出して 0 で終わる" "exit $RC"; fi
wf noauto --
if [ "$RC" = 2 ]; then ok "聞き方を決められない (端末も Claude Code も無い) とき 2 で終わる"; else ng "聞き方を決められないとき 2 で終わる" "exit $RC"; fi
wf badpreset -- '--ask-command={NOPE}'
if [ "$RC" = 2 ]; then ok "知らないプリセットで 2 で終わる"; else ng "知らないプリセットで 2 で終わる" "exit $RC"; fi
wf nooutput -- '--ask-command=echo hi'
if [ "$RC" = 2 ]; then ok "{OUTPUT_FILE} の無い独自コマンドで 2 で終わる"; else ng "{OUTPUT_FILE} の無い独自コマンドで 2 で終わる" "exit $RC"; fi

# ---- fixture で通し実行 ----
wf smoke -- "--ask-command={FIXTURE:$fixtures}"
st="$TMP/smoke.state"
if [ "$RC" = 0 ] && tail -n1 "$TMP/smoke.out" | jq -e 'type == "object" and has("status")' >/dev/null 2>&1; then
  ok "fixture で通しで動き、stdout の最後の行が status を持つ JSON になる"
else
  ng "fixture で通しで動き、stdout の最後の行が status を持つ JSON になる" "exit $RC: $(last_err smoke)"
fi
asks=$(find "$st/asks" -mindepth 2 -maxdepth 2 -type d ! -name '*-_preflight' 2>/dev/null | sort)
bad_layout=""
for d in $asks; do
  for f in question.md schema.json prompt.md out.json answer.json; do [ -f "$d/$f" ] || bad_layout="$bad_layout $d/$f"; done
done
if [ -n "$asks" ] && [ -z "$bad_layout" ]; then ok "質問ごとに asks/<run>/<連番>-<ID>/ に記録が残る ($(echo "$asks" | wc -l | tr -d ' ') 件)"
elif [ -z "$asks" ]; then warn "通し実行で agent に聞く工程が 1 つも動かなかった"
else ng "質問ごとに asks/<run>/<連番>-<ID>/ に記録が残る" "無いもの:$bad_layout"; fi
steps=$(find "$st/steps" -mindepth 2 -maxdepth 2 -type d 2>/dev/null | sort)
step_ids=$(for d in $steps; do basename "$d" | sed 's/^[0-9]*-//'; done)
bad_status=""
for d in $steps; do grep -qxE 'done|skipped' "$d/status" 2>/dev/null || bad_status="$bad_status $d"; done
if [ -n "$steps" ] && [ -z "$bad_status" ]; then ok "工程ごとに steps/<run>/<連番>-<ID>/status が残る ($(echo "$step_ids" | tr '\n' ' '))"
else ng "工程ごとに steps/<run>/<連番>-<ID>/status が残る" "工程が記録されていないか status が done でない:${bad_status:- (工程なし)}"; fi
missing_flow=""
for id in $step_ids; do grep -qF -- "$id" <<<"$flow" || missing_flow="$missing_flow $id"; done
if [ -n "$flow" ] && [ -n "$step_ids" ] && [ -z "$missing_flow" ]; then ok "動いた工程がすべてフローに載っている"
elif [ -n "$flow" ]; then ng "動いた工程がすべてフローに載っている" "載っていない工程:$missing_flow"; fi

# ---- 独自コマンド (プレースホルダの置き換え) ----
custom="if [ {ASK_ID} = _preflight ]; then echo '{\"ok\": true}'; else cat '$fixtures'/{ASK_ID}.json; fi > {OUTPUT_FILE} && test -f {PROMPT_FILE} && test -f {SCHEMA_FILE} && test -d {ASK_DIR}"
wf custom -- "--ask-command=$custom"
if [ "$RC" = 0 ]; then ok "独自コマンドのプレースホルダ ({PROMPT_FILE} {SCHEMA_FILE} {OUTPUT_FILE} {ASK_ID} {ASK_DIR}) が置き換わる"; else ng "独自コマンドのプレースホルダが置き換わる" "exit $RC: $(last_err custom)"; fi

# ---- 答えの検証と聞き直し ----
if [ -n "$asks" ]; then
  mkdir -p "$TMP/badfx"
  for f in "$fixtures"/*.json; do echo 'not json' > "$TMP/badfx/$(basename "$f")"; done
  wf badanswer WF_ASK_RETRIES=1 -- "--ask-command={FIXTURE:$TMP/badfx}"
  if [ "$RC" = 4 ] && grep -rqF '前回の答えの問題' "$TMP/badanswer.state/asks" 2>/dev/null; then ok "読めない答えは理由を付けて聞き直し、駄目なら 4 で終わる"
  else ng "読めない答えは理由を付けて聞き直し、駄目なら 4 で終わる" "exit $RC (prompt.md に「前回の答えの問題」があるか見る)"; fi
fi

# ---- {PARENT} と Stop hook ----
if [ -n "$asks" ]; then
  hook="$skill_dir/scripts/hooks/stop-pending-check.sh"
  (
    env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID -u WF_ASK_COMMAND WF_STATE_DIR="$TMP/parent.state" WF_ASK_POLL_INTERVAL=1 WF_ASK_TIMEOUT=60 \
      bash -c "$cmd $extra '--ask-command={PARENT}'" </dev/null >"$TMP/parent.out" 2>"$TMP/parent.err"
    echo $? > "$TMP/parent.rc"
  ) &
  hook_blocked=0 answered=0
  for _ in $(seq 1 120); do
    [ -f "$TMP/parent.rc" ] && break
    while IFS= read -r p; do
      d=$(dirname "$p"); id=$(basename "$d" | sed 's/^[0-9]*-//')
      if [ -x "$hook" ] && [ "$hook_blocked" = 0 ] && \
         echo "{\"cwd\":\"$PWD\"}" | WF_STATE_DIR="$TMP/parent.state" "$hook" 2>/dev/null | jq -e '.decision == "block"' >/dev/null 2>&1; then
        hook_blocked=1
      fi
      if grep -qF "ASK $id:" "$TMP/parent.err" && [ -f "$fixtures/$id.json" ] && [ ! -s "$d/out.json" ]; then
        cp "$fixtures/$id.json" "$d/out.json.tmp" && mv "$d/out.json.tmp" "$d/out.json"; answered=$((answered + 1))
      fi
    done < <(find "$TMP/parent.state/asks" -name pending 2>/dev/null)
    sleep 0.5
  done
  prc=$(cat "$TMP/parent.rc" 2>/dev/null || echo timeout)
  if [ "$prc" = 0 ] && [ "$answered" -gt 0 ]; then ok "{PARENT}: ASK 行と pending を出して待ち、out.json を書くと進む"; else ng "{PARENT}: ASK 行と pending を出して待ち、out.json を書くと進む" "exit $prc, 答えた数 $answered"; fi
  if [ "$hook_blocked" = 1 ]; then ok "{PARENT}: 回答待ちの間 Stop hook が終了を止める"; else ng "{PARENT}: 回答待ちの間 Stop hook が終了を止める" "$hook が無いか block を返さない"; fi
  if [ -z "$(find "$TMP/parent.state/asks" -name pending 2>/dev/null)" ]; then ok "{PARENT}: 終わったら pending が消える"; else ng "{PARENT}: 終わったら pending が消える"; fi
fi

# ---- 失敗の注入と相談 ----
[ -n "$fail_step" ] || fail_step=$(head -n1 <<<"$step_ids")
if [ -z "$fail_step" ]; then
  ng "失敗時の相談を確かめる工程がある" "通し実行で工程が記録されていない"
else
  recover_case() {  # NAME ANSWER_JSON [env...]
    local name="$1" answer="$2"; shift 2
    rm -rf "$TMP/fx-$name"; cp -R "$fixtures" "$TMP/fx-$name"
    printf '%s\n' "$answer" > "$TMP/fx-$name/recover-$fail_step.json"
    wf "$name" WF_FAIL_STEP="$fail_step" "$@" -- "--ask-command={FIXTURE:$TMP/fx-$name}"
  }
  recover_case retry '{"action":"retry","reason":"conformance"}'
  if [ "$RC" = 0 ] && grep -q 'injected failure' "$TMP/retry.err"; then ok "失敗の注入 ($fail_step) → 相談 → retry で最後まで進む"; else ng "失敗の注入 ($fail_step) → 相談 → retry で最後まで進む" "exit $RC: $(last_err retry)"; fi
  rq=$(find "$TMP/retry.state/asks" -type d -name "*-recover-$fail_step" | head -n1)
  if [ -n "$rq" ] && jq -e '.properties.action.enum | index("abort") and index("fix_workflow") and index("retry")' "$rq/schema.json" >/dev/null 2>&1 \
     && grep -q 'injected failure' "$rq/question.md"; then
    ok "相談の質問 recover-$fail_step にエラーの中身と action の選択肢が入る"
  else ng "相談の質問 recover-$fail_step にエラーの中身と action の選択肢が入る" "${rq:-記録が無い}"; fi
  recover_case abort '{"action":"abort","reason":"conformance"}'
  if [ "$RC" = 1 ]; then ok "相談で abort を選ぶと 1 で終わる"; else ng "相談で abort を選ぶと 1 で終わる" "exit $RC"; fi
  recover_case fix '{"action":"fix_workflow","reason":"conformance","fix_hint":"hint"}'
  diag="$TMP/fix.state/diagnosis.json"
  if [ "$RC" = 5 ] && grep -q '^NEEDS_FIX ' "$TMP/fix.err" && jq -e '.step and .reason and has("fix_hint") and has("error")' "$diag" >/dev/null 2>&1; then
    ok "相談で fix_workflow を選ぶと diagnosis.json を書き NEEDS_FIX を出して 5 で終わる"
  else ng "相談で fix_workflow を選ぶと diagnosis.json を書き NEEDS_FIX を出して 5 で終わる" "exit $RC"; fi
  recover_case badaction '{"action":"rm -rf /","reason":"conformance"}' WF_ASK_RETRIES=0
  if [ "$RC" = 4 ]; then ok "選択肢に無い action は受け付けず 4 で終わる"; else ng "選択肢に無い action は受け付けず 4 で終わる" "exit $RC"; fi
  recover_case limit '{"action":"retry","reason":"conformance"}' WF_RECOVER_MAX=0
  if [ "$RC" = 1 ]; then ok "相談の上限 (WF_RECOVER_MAX) を超えると 1 で終わる"; else ng "相談の上限を超えると 1 で終わる" "exit $RC"; fi
fi

echo "passed=$pass failed=$fail warns=$warns"
if [ "$fail" -gt 0 ]; then echo "NG conformance"; exit 1; fi
echo "OK conformance"
