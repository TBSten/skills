#!/usr/bin/env bash
# test-wf.sh: impl/bash/lib/wf.sh のテスト。偽の ask-command と偽の claude で動きを確かめる。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB="$HERE/../lib/wf.sh"
HOOK="$HERE/../../shared/stop-pending-check.sh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
pass=0 fail=0

ok()  { echo "ok   $1"; pass=$((pass + 1)); }
ng()  { echo "FAIL $1"; fail=$((fail + 1)); }

SCHEMA="$TMP/schema.json"
printf '{"type":"object","required":["kind"],"properties":{"kind":{"enum":["feat","fix"]}}}\n' > "$SCHEMA"

# 偽の claude: 引数を記録し、FAKE_CLAUDE_RESULT を result にした JSON を返す
mkdir -p "$TMP/bin"
cat > "$TMP/bin/claude" <<'EOF'
#!/usr/bin/env bash
if [ "${1:-}" = "--version" ]; then echo "${FAKE_CLAUDE_VERSION:-2.1.200} (Claude Code)"; exit 0; fi
echo "$*" >> "$FAKE_CLAUDE_LOG"
cat >/dev/null
jq -n --arg r "${FAKE_CLAUDE_RESULT:-{\"kind\":\"feat\"\}}" --argjson e "${FAKE_CLAUDE_ERROR:-false}" '{result: $r, is_error: $e}'
EOF
chmod +x "$TMP/bin/claude"

# 1 テストを素の環境で実行する: run NAME 'bash の本文'
run() {
  local name="$1" body="$2" state="$TMP/state-$1"
  env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID -u WF_ASK_COMMAND \
    PATH="$TMP/bin:$PATH" WF_STATE_DIR="$state" WF_ASK_POLL_INTERVAL=1 \
    FAKE_CLAUDE_LOG="$TMP/claude-$1.log" LIB="$LIB" HOOK="$HOOK" SCHEMA="$SCHEMA" T="$TMP" \
    bash -c "set -euo pipefail; source \"\$LIB\"; $body" </dev/null >"$TMP/$name.out" 2>"$TMP/$name.err"
}
expect_ok()   { if run "$1" "$2"; then ok "$1"; else ng "$1 (exit $?; $(tail -n2 "$TMP/$1.err" | tr '\n' ' '))"; fi; }
expect_code() { local c=0; run "$1" "$3" || c=$?; if [ "$c" = "$2" ]; then ok "$1"; else ng "$1 (want $2, got $c)"; fi; }

expect_ok custom-command '
  ask_init "echo \"{\\\"kind\\\":\\\"fix\\\"}\" > {OUTPUT_FILE}"
  a=$(ask_agent q1 "$SCHEMA" <<<"質問"); [ "$(jq -r .kind <<<"$a")" = fix ]'

printf '%s\n' 'ここが答え:' '```json' '{"kind":"feat"}' '```' > "$TMP/fenced.txt"
sed -i.bak '1d' "$TMP/fenced.txt" && rm -f "$TMP/fenced.txt.bak"
expect_ok fenced-answer '
  ask_init "cp \"$T/fenced.txt\" {OUTPUT_FILE}"
  a=$(ask_agent q1 "$SCHEMA" <<<"質問"); [ "$(jq -r .kind <<<"$a")" = feat ]'

expect_ok retry-then-valid '
  ask_init "if [ -f \"$T/once\" ]; then echo \"{\\\"kind\\\":\\\"fix\\\"}\"; else touch \"$T/once\"; echo \"{\\\"kind\\\":\\\"bad\\\"}\"; fi > {OUTPUT_FILE}"
  a=$(ask_agent q1 "$SCHEMA" <<<"質問"); [ "$(jq -r .kind <<<"$a")" = fix ]
  grep -q "のどれかにする" "$WF_STATE_DIR"/asks/*/001-q1/prompt.md'

expect_code always-invalid 4 '
  ask_init "echo \"{}\" > {OUTPUT_FILE}"
  ask_agent q1 "$SCHEMA" <<<"質問" >/dev/null'

expect_code timeout 4 '
  WF_ASK_TIMEOUT=1 WF_ASK_RETRIES=0
  ask_init "sleep 5; echo \"{\\\"kind\\\":\\\"fix\\\"}\" > {OUTPUT_FILE}"
  ask_agent q1 "$SCHEMA" <<<"質問" >/dev/null'

expect_ok fixture-and-preflight '
  mkdir -p "$T/fx"; echo "{\"kind\":\"feat\"}" > "$T/fx/q1.json"
  ask_init "{FIXTURE:$T/fx}"; ask_preflight
  a=$(ask_agent q1 "$SCHEMA" <<<"質問"); [ "$(jq -r .kind <<<"$a")" = feat ]'

expect_ok state-dir-with-space '
  WF_STATE_DIR="$T/dir with space"
  ask_init "cat {PROMPT_FILE} > /dev/null && echo \"{\\\"kind\\\":\\\"fix\\\"}\" > {OUTPUT_FILE}"
  a=$(ask_agent q1 "$SCHEMA" <<<"質問"); [ "$(jq -r .kind <<<"$a")" = fix ]'

expect_ok context-file '
  echo "ユーザは小さい PR を好む" > "$T/ctx.md"; export WF_CONTEXT_FILE="$T/ctx.md"
  ask_init "echo \"{\\\"kind\\\":\\\"fix\\\"}\" > {OUTPUT_FILE}"
  ask_agent q1 "$SCHEMA" <<<"質問" >/dev/null
  grep -q "小さい PR" "$WF_STATE_DIR"/asks/*/001-q1/prompt.md'

expect_code no-spec-no-tty 2 'ask_init ""'
expect_code unknown-preset 2 'ask_init "{NOPE}"'
expect_code missing-output-placeholder 2 'ask_init "echo hi"'
expect_code bad-id 2 'ask_init "{FIXTURE:/}"; ask_agent "a b" "$SCHEMA" <<<"q"'

expect_ok claude-default-forks '
  export CLAUDE_CODE_SESSION_ID=sess-123
  ask_init "{CLAUDE_DEFAULT}"
  ask_agent q1 "$SCHEMA" <<<"質問" >/dev/null
  ask_agent --no-context q2 "$SCHEMA" <<<"質問" >/dev/null
  sed -n 1p "$FAKE_CLAUDE_LOG" | grep -q -- "--resume sess-123 --fork-session"
  ! sed -n 2p "$FAKE_CLAUDE_LOG" | grep -q -- "--fork-session"'

expect_ok claude-old-version-no-fork '
  export CLAUDE_CODE_SESSION_ID=sess-123 FAKE_CLAUDE_VERSION=2.1.100
  ask_init "{CLAUDE_DEFAULT}"
  ask_agent q1 "$SCHEMA" <<<"質問" >/dev/null
  ! grep -q -- "--fork-session" "$FAKE_CLAUDE_LOG"'

expect_ok auto-detects-claude '
  export CLAUDECODE=1
  ask_init ""; [ "$ASK_SPEC" = "{CLAUDE_DEFAULT}" ]'

expect_code claude-is-error 4 '
  export FAKE_CLAUDE_ERROR=true FAKE_CLAUDE_RESULT="rate limited" WF_ASK_RETRIES=0
  ask_init "{CLAUDE_NO_CONTEXT}"
  ask_agent q1 "$SCHEMA" <<<"質問" >/dev/null'

expect_ok parent-mode-and-stop-hook '
  WF_ASK_TIMEOUT=20
  ask_init "{PARENT}"
  ( d=""
    for _ in $(seq 1 20); do d=$(dirname "$(find "$WF_STATE_DIR/asks" -name pending | head -n1)" 2>/dev/null) || true
      [ -n "$d" ] && [ "$d" != . ] && break; sleep 0.5; done
    echo "{\"cwd\":\"$PWD\"}" | WF_STATE_DIR="$WF_STATE_DIR" "$HOOK" > "$T/hook.json"
    echo "{\"kind\":\"feat\"}" > "$d/out.json" ) &
  a=$(ask_agent q1 "$SCHEMA" <<<"質問"); wait
  [ "$(jq -r .kind <<<"$a")" = feat ]
  [ "$(jq -r .decision "$T/hook.json")" = block ]
  [ -z "$(find "$WF_STATE_DIR/asks" -name pending)" ]'

# ---- step / ask / finish (1 行 1 工程の層) ----
expect_ok flow-meta-param-and-retry-with '
  echo "{\"action\":\"retry_with\",\"reason\":\"t\",\"params\":{\"BASE\":\"main\"}}" > "$T/fx-rw.json"
  mkdir -p "$T/fx2"; cp "$T/fx-rw.json" "$T/fx2/recover-collect-commits.json"
  wf_setup "--ask-command={FIXTURE:$T/fx2}"
  step_collect_commits_meta() { desc "集める"; param BASE master "^[a-z]+$"; }
  step_collect_commits() { [ "$WF_PARAM_BASE" = main ] && echo "$WF_PARAM_BASE" > "$WF_WORK_DIR/base.txt"; }
  step collect-commits
  [ "$(cat "$WF_WORK_DIR/base.txt")" = main ]
  grep -q "集める" "$WF_STATE_DIR"/asks/*/*-recover-collect-commits/question.md'

expect_ok flow-skippable '
  mkdir -p "$T/fx3"; echo "{\"action\":\"skip\",\"reason\":\"t\"}" > "$T/fx3/recover-notify.json"
  wf_setup "--ask-command={FIXTURE:$T/fx3}"
  step_notify_meta() { skippable; }
  step_notify() { return 1; }
  step notify
  [ "$(cat "$WF_STATE_DIR"/steps/*/001-notify/status)" = skipped ]'

expect_ok flow-finish-default-and-result '
  mkdir -p "$T/fx4"
  wf_setup "--ask-command={FIXTURE:$T/fx4}"
  [ "$( (finish) | jq -r .status)" = done ]
  echo "{\"status\":\"done\",\"n\":3}" > "$WF_WORK_DIR/result.json"
  [ "$( (finish) | jq -r .n)" = 3 ]
  [ "$( (finish "{\"status\":\"done\",\"n\":9}") | jq -r .n)" = 9 ]'

expect_ok flow-ask-step-can-ask '
  mkdir -p "$T/fx5"; echo "{\"kind\":\"fix\"}" > "$T/fx5/q1.json"
  wf_setup "--ask-command={FIXTURE:$T/fx5}"
  step_classify() { wf_ask q1 "$SCHEMA" <<<"質問" > "$WF_WORK_DIR/a.json"; }
  ask classify
  [ "$(jq -r .kind "$WF_WORK_DIR/a.json")" = fix ]'

expect_code flow-script-step-cannot-ask 2 '
  mkdir -p "$T/fx6"; echo "{\"kind\":\"fix\"}" > "$T/fx6/q1.json"
  wf_setup "--ask-command={FIXTURE:$T/fx6}"
  step_classify() { wf_ask q1 "$SCHEMA" <<<"質問" > "$WF_WORK_DIR/a.json"; }
  step classify'

expect_code flow-missing-function 2 '
  mkdir -p "$T/fx7"; wf_setup "--ask-command={FIXTURE:$T/fx7}"
  step no-such'

expect_code flow-detail-on-flow-line 2 '
  mkdir -p "$T/fx8"; wf_setup "--ask-command={FIXTURE:$T/fx8}"
  step_x() { :; }
  step x --desc "説明"'

expect_code flow-bad-param-decl 2 '
  mkdir -p "$T/fx9"; wf_setup "--ask-command={FIXTURE:$T/fx9}"
  step_x_meta() { param BASE main; }
  step_x() { :; }
  step x'

echo "passed=$pass failed=$fail"
if [ "$fail" -gt 0 ]; then echo "NG test-wf"; exit 1; fi
echo "OK test-wf"
