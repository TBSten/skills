#!/usr/bin/env bash
# check-impls.sh: impl/ の全言語の実装を確かめる (この skill 自体を直したときに実行する)。
#   各言語で一時ディレクトリに雛形を scaffold し、conformance.sh を通す。bash はライブラリの単体テストも回す。
#   check-impls.sh [--lang bash|python|node]...   (省略時は全言語)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$HERE/../.."
langs=()
while [ $# -gt 0 ]; do
  case "$1" in
    --lang) shift; langs+=("${1:-}") ;;
    --lang=*) langs+=("${1#*=}") ;;
    -h|--help) sed -n '2,4p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "ERROR: 知らない引数: $1" >&2; exit 2 ;;
  esac
  shift
done
[ "${#langs[@]}" -gt 0 ] || langs=(bash python node)

failed=()
if printf '%s\n' "${langs[@]}" | grep -qx bash; then
  echo "== bash: impl/bash/test/test-wf.sh"
  bash "$ROOT/impl/bash/test/test-wf.sh" | tail -n 2 || failed+=("bash-unit")
fi
for lang in "${langs[@]}"; do
  case "$lang" in
    bash) ext=sh; runner=bash ;;
    python) ext=py; runner=python3 ;;
    node) ext=mjs; runner=node ;;
    *) echo "ERROR: 知らない言語: $lang" >&2; exit 2 ;;
  esac
  tmp=$(mktemp -d)
  mkdir -p "$tmp/skill" "$tmp/fx"
  printf -- '---\nname: demo\ndescription: demo\n---\n\n# demo\n' > "$tmp/skill/SKILL.md"
  printf '# a\n' > "$tmp/a.md"; printf '# b\n' > "$tmp/b.md"
  echo '{"file": "./a.md", "priority": "high", "reason": "conformance"}' > "$tmp/fx/decide-example.json"
  "$ROOT/scripts/build/scaffold.sh" --dest "$tmp/skill" --name demo-flow --lang "$lang" >/dev/null
  echo "== $lang: conformance"
  if (cd "$tmp" && "$ROOT/scripts/check/conformance.sh" --skill-dir skill --cmd "$runner skill/scripts/demo-flow.$ext" --fixtures fx) > "$tmp/result" 2>&1; then
    tail -n 2 "$tmp/result"
  else
    grep -E '^(NG|     )' "$tmp/result" || true; tail -n 2 "$tmp/result"; failed+=("$lang")
  fi
  echo "== $lang: flow"
  flow_ng=""
  # 対象が無いとき、途中の finish で終わり、後ろの工程が動かない
  mkdir -p "$tmp/empty"
  if out=$(cd "$tmp/empty" && WF_STATE_DIR="$tmp/empty/.wf" env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID \
      $runner "$tmp/skill/scripts/demo-flow.$ext" "--ask-command={FIXTURE:$tmp/fx}" 2>/dev/null </dev/null) \
     && [ "$(tail -n1 <<<"$out" | jq -r .status)" = done ] \
     && [ "$(find "$tmp/empty/.wf/steps" -mindepth 2 -maxdepth 2 -type d | wc -l | tr -d ' ')" = 1 ]; then
    echo "ok   途中の finish で終わり、後ろの工程が動かない"
  else echo "NG   途中の finish で終わり、後ろの工程が動かない"; flow_ng=1; fi
  # 聞く工程を step と書くと 2 で終わる
  sed -e 's/^ask  decide$/step decide/' -e 's/ask("decide")/step("decide")/' "$tmp/skill/scripts/demo-flow.$ext" > "$tmp/skill/scripts/bad-kind.$ext"
  rc=0
  (cd "$tmp" && WF_STATE_DIR="$tmp/.wf-kind" env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID \
    $runner "skill/scripts/bad-kind.$ext" "--ask-command={FIXTURE:$tmp/fx}" >/dev/null 2>"$tmp/kind.err" </dev/null) || rc=$?
  if [ "$rc" = 2 ] && ! cmp -s "$tmp/skill/scripts/demo-flow.$ext" "$tmp/skill/scripts/bad-kind.$ext" && grep -q 'ask' "$tmp/kind.err"; then
    echo "ok   step の工程が agent に聞くと 2 で終わる"
  else echo "NG   step の工程が agent に聞くと 2 で終わる (exit $rc)"; flow_ng=1; fi
  # 工程のファイルが無いと 2 で終わる
  sed -e 's/^step apply$/step no-such-step/' -e 's/step("apply")/step("no-such-step")/' "$tmp/skill/scripts/demo-flow.$ext" > "$tmp/skill/scripts/bad-step.$ext"
  rc=0
  (cd "$tmp" && WF_STATE_DIR="$tmp/.wf-step" env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID \
    $runner "skill/scripts/bad-step.$ext" "--ask-command={FIXTURE:$tmp/fx}" >/dev/null 2>"$tmp/step.err" </dev/null) || rc=$?
  if [ "$rc" = 2 ] && grep -q 'no-such-step' "$tmp/step.err"; then
    echo "ok   工程の本体が無いと 2 で終わる"
  else echo "NG   工程の本体が無いと 2 で終わる (exit $rc)"; flow_ng=1; fi
  [ -z "$flow_ng" ] || failed+=("$lang-flow")
  rm -rf "$tmp"
done
if [ "${#failed[@]}" -gt 0 ]; then echo "NG check-impls: ${failed[*]}"; exit 1; fi
echo "OK check-impls: ${langs[*]}"
