#!/usr/bin/env bash
# detect.sh の結果を読み、PR の head commit に commit status `pr-conflict` を付ける / 外す。
#   - コンフリクトしていて、まだ failure が付いていない  → failure を付ける (flagged)
#   - コンフリクトしておらず、failure が付いたままになっている → success で上書きする (cleared)
#   - それ以外は何もしない (unchanged)。調べられなかった PR は飛ばす (skipped)
# 状態が変わる PR にしか書かないので、何度実行しても同じ結果になり、余計な通知も出ない。
# PR を直して push すると head が変わり、新しい head には印が無い状態に戻る (外す操作は要らない)。
#
# usage: set-status.sh [--repo OWNER/NAME] [--remote NAME] [--from FILE] [--dry-run]
#   --from     detect.sh の JSON (既定: stdin)
#   --dry-run  書き込まず、何をするかだけを出す
# stdout: JSON 配列。PR 1 本につき {number, head_sha, action: flagged|cleared|unchanged|skipped, description}
# 依存: gh (REST の gh api だけを使う。GH_TOKEN に statuses: write が要る) / jq
set -euo pipefail
# shellcheck source=scripts/pr-conflict/lib.sh
source "$(dirname "$0")/lib.sh"

repo="" remote="origin" from="-" dry_run=false
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) repo="${2:?}"; shift 2 ;;
    --remote) remote="${2:?}"; shift 2 ;;
    --from) from="${2:?}"; shift 2 ;;
    --dry-run) dry_run=true; shift ;;
    -h | --help) sed -n '2,13p' "$0"; exit 0 ;;
    *) die "未知の引数 '$1'" "" "--help で usage を確認する" ;;
  esac
done
require_cmd gh jq
repo="$(resolve_repo_slug "$repo" "$remote")"
if [ "$from" != "-" ] && [ ! -f "$from" ]; then
  die "ファイル '$from' が無い" "detect.sh の結果を読む" "scripts/pr-conflict/detect.sh > FILE で作ってから --from FILE で渡す"
fi
input="$(cat "$from")"
jq -e 'type == "array"' >/dev/null 2>&1 <<<"$input" ||
  die "入力が JSON 配列でない" "detect.sh の stdout をそのまま渡す必要がある" "scripts/pr-conflict/detect.sh | scripts/pr-conflict/set-status.sh"

doc_url="${GITHUB_SERVER_URL:-https://github.com}/$repo/blob/HEAD/.github/pr-conflict/README.md"

# PR ごとに何をするかを決める (ここまでは書き込まない)
plan="$(jq -c '[.[] | {number, head_sha, base_ref, files_count: (.files | length)} + (
  if .conflict == null then {action: "skipped", state: null, description: ("調べられなかった: " + (.error // "理由不明"))}
  elif .conflict and (.status.state != "failure") then
    {action: "flagged", state: "failure",
     description: "\(.base_ref) とコンフリクト (\(.files | length) files)。\(.base_ref) を merge して解消する"}
  elif (.conflict | not) and (.status.state == "failure") then
    {action: "cleared", state: "success", description: "\(.base_ref) とのコンフリクトは解消済み"}
  else {action: "unchanged", state: null, description: (if .conflict then "コンフリクトしたまま (印は付いている)" else "コンフリクトなし" end)}
  end)]' <<<"$input")"

while IFS= read -r item; do
  action="$(jq -r '.action' <<<"$item")"
  number="$(jq -r '.number' <<<"$item")"
  echo "set-status: #$number $action$([ "$dry_run" = true ] && echo ' (dry-run)')" >&2
  [ "$action" = skipped ] && warn "PR #$number を飛ばした: $(jq -r '.description' <<<"$item")"
  case "$action" in flagged | cleared) ;; *) continue ;; esac
  [ "$dry_run" = true ] && continue
  sha="$(jq -r '.head_sha' <<<"$item")"
  # description は 140 文字まで (GitHub の上限)
  gh api -X POST "repos/$repo/statuses/$sha" \
    -f state="$(jq -r '.state' <<<"$item")" \
    -f context="$PC_CONTEXT" \
    -f description="$(jq -r '.description | .[0:140]' <<<"$item")" \
    -f target_url="$doc_url" >/dev/null ||
    die "PR #$number の commit status を書けない (gh api -X POST repos/$repo/statuses/$sha)" \
      "コンフリクトの印を付けられない / 外せない" \
      "GH_TOKEN に statuses: write の権限があるか確認する (workflow なら permissions に statuses: write)"
done < <(jq -c '.[]' <<<"$plan")

jq '[.[] | {number, head_sha, action, description}]' <<<"$plan"
