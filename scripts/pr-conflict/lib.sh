# shellcheck shell=bash
# pr-conflict の script 共通処理。各 script から `source` して使う (単体では実行しない)。

# コンフリクトの印として PR の head commit に付ける commit status の context
# shellcheck disable=SC2034 # 読み込み元の script が使う
PC_CONTEXT="pr-conflict"

# die <何が> <なぜ> <どう直すか>
die() {
  {
    echo "ERROR: $1"
    [ -n "${2:-}" ] && echo "  why: $2"
    [ -n "${3:-}" ] && echo "  fix: $3"
  } >&2
  exit 1
}

warn() { echo "WARN: $*" >&2; }

require_cmd() {
  local cmd
  for cmd in "$@"; do
    command -v "$cmd" >/dev/null 2>&1 ||
      die "command '$cmd' が見つからない" \
        "pr-conflict の script は $* を使う" \
        "'$cmd' をインストールする (GitHub の ubuntu runner には git / gh / jq が入っている)"
  done
}

# owner/name 形式の検証
require_repo_slug() {
  [[ "$1" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] ||
    die "repo '$1' の形式が不正" "owner/name 形式である必要がある" "例: --repo TBSten/skills"
}

# repo の owner/name を決める: 引数 > $GITHUB_REPOSITORY > remote の URL
resolve_repo_slug() {
  local given="$1" remote="$2" url slug
  if [ -n "$given" ]; then
    slug="$given"
  elif [ -n "${GITHUB_REPOSITORY:-}" ]; then
    slug="$GITHUB_REPOSITORY"
  else
    url="$(git remote get-url "$remote" 2>/dev/null)" ||
      die "remote '$remote' の URL を読めない" "repo の owner/name を決められない" "--repo OWNER/NAME を渡す"
    url="${url%.git}"
    slug="$(printf '%s' "$url" | sed -E 's#^.*[:/]([^/:]+/[^/]+)$#\1#')"
  fi
  require_repo_slug "$slug"
  printf '%s' "$slug"
}

# gh api の一覧を 100 件ずつ最後のページまで読み、1 つの JSON 配列にして出す
# (--paginate は環境によって 1 ページ目で黙って止まるため使わない)
# usage: gh_api_all <path (クエリ無し)> [<追加のクエリ k=v>...]
gh_api_all() {
  local path="$1" page=1 chunk count query
  shift
  query="per_page=100"
  for kv in "$@"; do query="$query&$kv"; done
  local all="[]"
  while :; do
    chunk="$(gh api "$path?$query&page=$page")" || return 1
    count="$(jq 'length' <<<"$chunk")"
    all="$(jq -c -n --argjson a "$all" --argjson b "$chunk" '$a + $b')"
    [ "$count" -lt 100 ] && break
    page=$((page + 1))
  done
  printf '%s\n' "$all"
}
