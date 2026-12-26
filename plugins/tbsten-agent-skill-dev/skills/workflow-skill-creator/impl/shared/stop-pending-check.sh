#!/usr/bin/env bash
# stop-pending-check.sh: Claude Code の Stop hook。
# {PARENT} モードのワークフローが回答待ちの質問を持っている間は、agent のターン終了を止める。
# 登録例 (.claude/settings.json):
#   {"hooks":{"Stop":[{"hooks":[{"type":"command","command":".claude/skills/NAME/scripts/hooks/stop-pending-check.sh"}]}]}}
set -euo pipefail

input=$(cat || true)
cwd=$(printf '%s' "$input" | jq -r '.cwd // empty' 2>/dev/null || true)
[ -n "$cwd" ] || cwd=$(pwd)
state_dir="${WF_STATE_DIR:-.wf}"
case "$state_dir" in /*) ;; *) state_dir="$cwd/$state_dir" ;; esac
[ -d "$state_dir/asks" ] || exit 0

pending=()
while IFS= read -r -d '' f; do
  pid=$(cat "$f" 2>/dev/null || true)
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    pending+=("$(dirname "$f")")
  fi
done < <(find "$state_dir/asks" -name pending -type f -print0 2>/dev/null)

[ "${#pending[@]}" -gt 0 ] || exit 0

reason="ワークフローが回答を待っている。次の質問に答えてから終了する:"
for d in "${pending[@]}"; do
  reason="$reason $d/prompt.md を読み、答えの JSON を $d/out.json に書く。"
done
jq -n --arg r "$reason" '{decision: "block", reason: $r}'
