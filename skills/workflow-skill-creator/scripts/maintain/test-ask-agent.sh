#!/usr/bin/env bash
# test-ask-agent.sh: assets/build/lib/ask-agent.sh のテスト。偽の ask-command と偽の claude で動きを確かめる。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB="$HERE/../../assets/build/lib/ask-agent.sh"
HOOK="$HERE/../../assets/build/lib/stop-pending-check.sh"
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

echo "passed=$pass failed=$fail"
if [ "$fail" -gt 0 ]; then echo "NG test-ask-agent"; exit 1; fi
echo "OK test-ask-agent"
