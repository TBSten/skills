#!/usr/bin/env bash
# pr-conflict の script (detect.sh / set-status.sh) を、手元に作った git リポジトリと偽の gh で確かめる。
# ネットワークも GitHub の権限も使わない。scripts/pr-conflict/ を変えたら通す (CI: pr-conflict-check.yml)。
#
# usage: run.sh
# 作る状況 (PR 番号は refs/pull/N/head):
#   #1 コンフリクトなし                         → conflict=false / unchanged
#   #2 main と同じ行を変えた (日本語・空白のパス) → conflict=true  / flagged
#   #3 コンフリクトなし、failure が付いたまま     → conflict=false / cleared
#   #4 コンフリクト、failure が付いている         → conflict=true  / unchanged
#   #5 base が #1 のブランチ (stack)。親と同じ行  → conflict=true  / flagged (base は main でなく親)
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
scripts="$(cd "$here/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

fail=0
check() { # check <説明> <実際> <期待>
  if [ "$2" = "$3" ]; then
    echo "ok   $1"
  else
    echo "FAIL $1"
    echo "  expected: $3"
    echo "  actual:   $2"
    fail=1
  fi
}

export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
g() { git -c init.defaultBranch=main -c advice.detachedHead=false "$@"; }

# --- origin (bare) と、PR の head・base になる commit を作る ---
g init --quiet --bare "$tmp/origin.git"
g init --quiet "$tmp/seed"
cd "$tmp/seed"
commit() { g add -A && g commit --quiet -m "$1"; }
mkdir -p "docs/日本語 dir"
printf 'line1\nline2\nline3\n' >a.txt
printf 'one\ntwo\n' >"docs/日本語 dir/b c.md"
printf 'x\n' >c.txt
printf 'keep\n' >d.txt
commit base

g checkout --quiet -b pr1 && printf 'new\n' >e.txt && printf 'x by pr1\n' >c.txt && commit pr1
g checkout --quiet -b pr5 && printf 'x by pr5\n' >c.txt && commit pr5 # pr1 の上に積む
g checkout --quiet pr1 && printf 'x by pr1 again\n' >c.txt && commit "pr1 moves" # 親が同じ行を動かす
g checkout --quiet -b pr2 main
printf 'line1\nline2 by pr2\nline3\n' >a.txt
printf 'one by pr2\ntwo\n' >"docs/日本語 dir/b c.md"
commit pr2
g checkout --quiet -b pr3 main && printf 'keep by pr3\n' >d.txt && commit pr3
g checkout --quiet -b pr4 main && printf 'line1\nline2 by pr4\nline3\n' >a.txt && commit pr4
g checkout --quiet main
printf 'line1\nline2 by main\nline3\n' >a.txt
printf 'one by main\ntwo\n' >"docs/日本語 dir/b c.md"
commit "main moves"

g push --quiet "$tmp/origin.git" main pr1 \
  pr1:refs/pull/1/head pr2:refs/pull/2/head pr3:refs/pull/3/head pr4:refs/pull/4/head pr5:refs/pull/5/head
sha() { g -C "$tmp/seed" rev-parse "$1"; }

# --- 偽の gh: 一覧と commit status を fixture から返し、書き込みは posts.log に残す ---
export FIXTURE="$tmp/fixture"
mkdir -p "$FIXTURE/statuses" "$tmp/bin"
: >"$FIXTURE/posts.log"
pr_json() { # pr_json <number> <head ブランチ> <base> <本文>
  jq -n --argjson n "$1" --arg ref "$2" --arg sha "$(sha "$2")" --arg base "$3" --arg body "$4" '{
    number: $n, title: "PR \($n)", html_url: "https://example.com/pull/\($n)", draft: false,
    user: {login: "someone"}, body: $body, head: {ref: $ref, sha: $sha}, base: {ref: $base}}'
}
{
  pr_json 1 pr1 main ""
  pr_json 2 pr2 main "_Requested by x · [project thread](https://claude.ai/code/project/chan_1?thread=cmsg_AbC123)_"
  pr_json 3 pr3 main ""
  pr_json 4 pr4 main ""
  pr_json 5 pr5 pr1 ""
} | jq -s '.' >"$FIXTURE/pulls.json"
failure='[{"context":"other","state":"success","created_at":"2026-01-03T00:00:00Z"},
  {"context":"pr-conflict","state":"failure","created_at":"2026-01-02T00:00:00Z"},
  {"context":"pr-conflict","state":"success","created_at":"2026-01-01T00:00:00Z"}]'
printf '%s' "$failure" >"$FIXTURE/statuses/$(sha pr3).json"
printf '%s' "$failure" >"$FIXTURE/statuses/$(sha pr4).json"

cat >"$tmp/bin/gh" <<'STUB'
#!/usr/bin/env bash
set -euo pipefail
[ "${1:-}" = api ] || { echo "偽の gh: api 以外は呼ばれない想定: $*" >&2; exit 2; }
shift
method=GET path="" fields=()
while [ $# -gt 0 ]; do
  case "$1" in
    -X) method="$2"; shift 2 ;;
    -f) fields+=("$2"); shift 2 ;;
    *) path="$1"; shift ;;
  esac
done
case "$method $path" in
  "GET repos/x/y/pulls?"*"state=open"*"page=1") cat "$FIXTURE/pulls.json" ;;
  "GET repos/x/y/commits/"*"/statuses?"*)
    sha="${path#repos/x/y/commits/}"; sha="${sha%%/*}"
    cat "$FIXTURE/statuses/$sha.json" 2>/dev/null || echo '[]' ;;
  "POST repos/x/y/statuses/"*)
    printf '%s' "${path##*/}" >>"$FIXTURE/posts.log"
    printf '\t%s' "${fields[@]}" >>"$FIXTURE/posts.log"
    printf '\n' >>"$FIXTURE/posts.log"
    echo '{}' ;;
  *) echo "偽の gh: 想定外の呼び出し: $method $path" >&2; exit 2 ;;
esac
STUB
chmod +x "$tmp/bin/gh"
export PATH="$tmp/bin:$PATH"
unset GITHUB_REPOSITORY GITHUB_SERVER_URL

# --- detect.sh: shallow clone から始めても、全履歴を取り直して正しく判定する ---
g clone --quiet --depth 1 "file://$tmp/origin.git" "$tmp/work"
cd "$tmp/work"
"$scripts/detect.sh" --repo x/y >"$tmp/detect.json" 2>"$tmp/detect.err" || {
  cat "$tmp/detect.err"
  echo "FAIL detect.sh が失敗した"
  exit 1
}
check "shallow clone を取り直す" "$(g rev-parse --is-shallow-repository)" "false"
check "PR ごとのコンフリクトの判定" \
  "$(jq -c 'map({(.number | tostring): .conflict}) | add' "$tmp/detect.json")" \
  '{"1":false,"2":true,"3":false,"4":true,"5":true}'
check "コンフリクトしたパス (日本語と空白を含む)" \
  "$(jq -c '.[] | select(.number == 2) | .files' "$tmp/detect.json")" '["a.txt","docs/日本語 dir/b c.md"]'
check "stack した PR は親のブランチと比べる" \
  "$(jq -c '.[] | select(.number == 5) | [.base_ref, .base_sha, .files]' "$tmp/detect.json")" \
  "[\"pr1\",\"$(sha pr1)\",[\"c.txt\"]]"
check "head と base の SHA" \
  "$(jq -c '.[] | select(.number == 2) | [.head_sha, .base_sha]' "$tmp/detect.json")" "[\"$(sha pr2)\",\"$(sha main)\"]"
check "付いている印は同じ context の最新を読む" \
  "$(jq -c 'map({(.number | tostring): .status.state}) | add' "$tmp/detect.json")" \
  '{"1":null,"2":null,"3":"failure","4":"failure","5":null}'
check "PR 本文から project thread の id を拾う" \
  "$(jq -c 'map(.claude_thread)' "$tmp/detect.json")" '[null,"cmsg_AbC123",null,null,null]'
check "作業ツリーと origin/* を動かさない" \
  "$(g status --porcelain | wc -l | tr -d ' ') $(g for-each-ref --format='%(refname)' refs/remotes | tr '\n' ' ')" \
  "0 refs/remotes/origin/HEAD refs/remotes/origin/main "
check "--pr で絞る" "$("$scripts/detect.sh" --repo x/y --pr 4 --pr 1 2>/dev/null | jq -c 'map(.number)')" "[1,4]"

# --- set-status.sh ---
check "--dry-run は書き込まない" \
  "$("$scripts/set-status.sh" --repo x/y --from "$tmp/detect.json" --dry-run 2>/dev/null | jq -c 'map(.action)') $(wc -l <"$FIXTURE/posts.log" | tr -d ' ')" \
  '["unchanged","flagged","cleared","unchanged","flagged"] 0'
"$scripts/set-status.sh" --repo x/y <"$tmp/detect.json" >"$tmp/set.json" 2>"$tmp/set.err" || {
  cat "$tmp/set.err"
  echo "FAIL set-status.sh が失敗した"
  exit 1
}
check "PR ごとの action" "$(jq -c 'map({(.number | tostring): .action}) | add' "$tmp/set.json")" \
  '{"1":"unchanged","2":"flagged","3":"cleared","4":"unchanged","5":"flagged"}'
doc="https://github.com/x/y/blob/HEAD/.github/pr-conflict/README.md"
check "状態が変わる PR にだけ書く" "$(cat "$FIXTURE/posts.log")" "$(
  printf '%s\tstate=failure\tcontext=pr-conflict\tdescription=main とコンフリクト (2 files)。main を merge して解消する\ttarget_url=%s\n' "$(sha pr2)" "$doc"
  printf '%s\tstate=success\tcontext=pr-conflict\tdescription=main とのコンフリクトは解消済み\ttarget_url=%s\n' "$(sha pr3)" "$doc"
  printf '%s\tstate=failure\tcontext=pr-conflict\tdescription=pr1 とコンフリクト (1 files)。pr1 を merge して解消する\ttarget_url=%s' "$(sha pr5)" "$doc"
)"

# --- 調べられなかった PR (head を fetch できない) は飛ばし、印に触らない ---
jq '. + [{number: 9, title: "gone", html_url: "", draft: false, user: {login: "x"}, body: null,
  head: {ref: "gone", sha: "0000000000000000000000000000000000000000"}, base: {ref: "main"}}]' \
  "$FIXTURE/pulls.json" >"$FIXTURE/pulls.tmp" && mv "$FIXTURE/pulls.tmp" "$FIXTURE/pulls.json"
: >"$FIXTURE/posts.log"
"$scripts/detect.sh" --repo x/y --pr 9 2>/dev/null >"$tmp/detect9.json"
check "fetch できない PR は conflict=null と理由を返す" \
  "$(jq -c '.[0] | [.conflict, (.error | startswith("PR の head を fetch できない"))]' "$tmp/detect9.json")" '[null,true]'
check "調べられなかった PR は飛ばす" \
  "$("$scripts/set-status.sh" --repo x/y --from "$tmp/detect9.json" 2>/dev/null | jq -c 'map(.action)') $(wc -l <"$FIXTURE/posts.log" | tr -d ' ')" \
  '["skipped"] 0'

# --- 使い方の誤りは、何が・なぜ・どう直すかを出して止まる ---
check "入力が配列でなければ止まる" \
  "$(echo '{}' | "$scripts/set-status.sh" --repo x/y 2>&1 >/dev/null | head -1; echo "rc=${PIPESTATUS[1]}")" \
  "ERROR: 入力が JSON 配列でない
rc=1"

if [ "$fail" -ne 0 ]; then
  echo "pr-conflict check: FAILED"
  exit 1
fi
echo "pr-conflict check: all passed"
