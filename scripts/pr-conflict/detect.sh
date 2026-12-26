#!/usr/bin/env bash
# open な PR が base とコンフリクトしているかを調べ、JSON で出す (読むだけ。何も書き換えない)。
# GitHub の mergeable は計算が遅れて null になることがあるので使わず、PR の head と base を fetch して
# `git merge-tree --write-tree` で手元で merge を試す。作業ツリーと index には触らない。
# skills リポジトリの checkout の中で実行する。shallow clone なら履歴を取り直す (merge base が要るため)。
#
# usage: detect.sh [--repo OWNER/NAME] [--remote NAME] [--pr N]...
#   --repo    調べる repo (既定: $GITHUB_REPOSITORY、無ければ remote の URL から決める)
#   --remote  fetch する remote (既定: origin)
#   --pr      この番号の PR だけを調べる (複数回書ける。既定: open な PR すべて)
# stdout: JSON 配列。PR 1 本につき
#   {number, title, url, author, draft, head_ref, head_sha, base_ref, base_sha,
#    conflict: true|false|null, files: [コンフリクトしたパス], error: 調べられなかった理由 | null,
#    status: {state, created_at} | null   … head に付いている pr-conflict の commit status (最新)
#    claude_thread: PR 本文の project thread の id | null}
# 依存: git 2.38 以上 / gh (REST の gh api だけを使う) / jq
set -euo pipefail
# shellcheck source=scripts/pr-conflict/lib.sh
source "$(dirname "$0")/lib.sh"

repo="" remote="origin"
only=()
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) repo="${2:?}"; shift 2 ;;
    --remote) remote="${2:?}"; shift 2 ;;
    --pr) only+=("${2:?}"); shift 2 ;;
    -h | --help) sed -n '2,16p' "$0"; exit 0 ;;
    *) die "未知の引数 '$1'" "" "--help で usage を確認する" ;;
  esac
done
require_cmd git gh jq
git rev-parse --is-inside-work-tree >/dev/null 2>&1 ||
  die "git の作業ツリーの外で実行された" "PR の head と base を fetch して merge を試すため" "skills リポジトリの checkout の中で実行する"
# -h は usage を出して 0 以外で終わるので、出力だけを見る
merge_tree_usage="$(git merge-tree -h 2>&1 || true)"
grep -q -- '--write-tree' <<<"$merge_tree_usage" ||
  die "git が古い ($(git --version))" "git merge-tree --write-tree は git 2.38 以上にある" "git を 2.38 以上にする"
repo="$(resolve_repo_slug "$repo" "$remote")"

if [ "$(git rev-parse --is-shallow-repository)" = true ]; then
  echo "detect: shallow clone なので履歴を取り直す" >&2
  git fetch --quiet --unshallow "$remote" ||
    die "履歴を取り直せない (git fetch --unshallow $remote)" "merge base を求めるのに全履歴が要る" "ネットワークと remote を確認する。CI では actions/checkout に fetch-depth: 0 を付ける"
fi

prs="$(gh_api_all "repos/$repo/pulls" "state=open")" ||
  die "open な PR を一覧できない (gh api repos/$repo/pulls)" "" "GH_TOKEN に pull-requests: read の権限があるか確認する"
if [ "${#only[@]}" -gt 0 ]; then
  prs="$(jq -c --args '[.[] | select(.number as $n | $ARGS.positional | map(tonumber) | index($n))]' "${only[@]}" <<<"$prs")"
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
result="[]"
while IFS= read -r pr; do
  number="$(jq -r '.number' <<<"$pr")"
  base_ref="$(jq -r '.base.ref' <<<"$pr")"
  head_sha="$(jq -r '.head.sha' <<<"$pr")"
  conflict=null files="[]" error=null base_sha=""

  # fetch した先は専用の ref に置く (origin/* を動かさない)。fork の PR も refs/pull/N/head で取れる
  if ! git fetch --quiet "$remote" "+refs/pull/$number/head:refs/pr-conflict/pr/$number" 2>"$tmp/err"; then
    error="$(jq -Rs '"PR の head を fetch できない: " + .' <"$tmp/err")"
  elif ! git fetch --quiet "$remote" "+refs/heads/$base_ref:refs/pr-conflict/base/$base_ref" 2>"$tmp/err"; then
    error="$(jq -Rs '"base を fetch できない: " + .' <"$tmp/err")"
  else
    base_sha="$(git rev-parse "refs/pr-conflict/base/$base_ref")"
    # GitHub の一覧が古い head を返すことがあるので、fetch した head を正とする
    head_sha="$(git rev-parse "refs/pr-conflict/pr/$number")"
    rc=0
    git merge-tree --write-tree -z --name-only --no-messages "$base_sha" "$head_sha" >"$tmp/out" 2>"$tmp/err" || rc=$?
    case "$rc" in
      0) conflict=false ;;
      1)
        conflict=true
        # -z の出力は <tree の OID>\0<パス>\0<パス>\0...。先頭の OID を除いた残りがコンフリクトしたパス
        files="$(jq -Rs -c 'split("\u0000") | .[1:] | map(select(length > 0)) | unique' <"$tmp/out")"
        ;;
      *) error="$(jq -Rs '"git merge-tree が失敗した: " + .' <"$tmp/err")" ;;
    esac
  fi

  status=null
  if statuses="$(gh api "repos/$repo/commits/$head_sha/statuses?per_page=100" 2>"$tmp/err")"; then
    # 新しい順に返るので、同じ context の先頭が最新
    status="$(jq -c --arg ctx "$PC_CONTEXT" '[.[] | select(.context == $ctx)][0] | if . then {state, created_at} else null end' <<<"$statuses")"
  else
    warn "PR #$number の commit status を読めない: $(cat "$tmp/err")"
  fi

  result="$(jq -c \
    --argjson pr "$pr" --arg head_sha "$head_sha" --arg base_sha "$base_sha" \
    --argjson conflict "$conflict" --argjson files "$files" --argjson error "$error" --argjson status "$status" \
    '. + [{
      number: $pr.number, title: $pr.title, url: $pr.html_url, author: $pr.user.login, draft: $pr.draft,
      head_ref: $pr.head.ref, head_sha: $head_sha, base_ref: $pr.base.ref, base_sha: $base_sha,
      conflict: $conflict, files: $files, error: $error, status: $status,
      claude_thread: (($pr.body // "") | [scan("[?&]thread=(cmsg_[A-Za-z0-9]+)")][0][0] // null)
    }]' <<<"$result")"
  echo "detect: #$number conflict=$conflict files=$(jq 'length' <<<"$files")" >&2
done < <(jq -c '.[]' <<<"$prs")

jq '.' <<<"$result"
