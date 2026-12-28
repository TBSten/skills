# shellcheck shell=bash
# wf.sh: ワークフロー CLI の bash 実装 (workflow-skill-creator の references/spec/workflow-cli.md を満たす)。
# 生成した skill の scripts/lib/ にコピーして source する。
# このファイルは手で編集しない。更新は workflow-skill-creator の scaffold.sh --update-lib で行う。
#
# エントリーポイントから使う関数 (flow:begin〜flow:end の間に、1 行 1 工程で書く):
#   wf_setup "$@"            標準の引数を処理し、steps/*.sh を source し、聞き方を決めて疎通確認する
#   step ID                  script で進める工程を実行する。本体は steps/ の関数 step_<ID> (ID の - と . は _ に読み替える)
#   ask ID                   agent に聞く工程を実行する。本体の置き方は step と同じで、中で wf_ask を呼ぶ
#                            (step の工程が wf_ask を呼ぶと 2 で終わる。聞く工程は必ず ask と書く)
#   finish [JSON]            結果の JSON を stdout の最後の行に出して 0 で終わる。
#                            JSON を省くと $WF_WORK_DIR/result.json、それも無ければ {"status":"done"} を出す
#                            (result.json は wf_setup が消すので、前回の実行の結果は出ない)
#   分岐は「if 条件の関数; then step ID; fi」と書く。条件の関数は、その値を作る工程のファイルに置く
# 工程のファイル (steps/<ID>.sh) に書くもの:
#   step_<ID>()              工程の本体。失敗は非 0 終了で表す (失敗したら lib が agent に相談する)
#   step_<ID>_meta()         工程の説明と、agent が変えてよい値。中で次を呼ぶ (どれも省ける)
#                              desc "何をする工程か"            失敗時の相談に使う
#                              param NAME 値 '正規表現'         工程の中で $WF_PARAM_NAME で読める
#                              skippable                        飛ばしても後の工程が成り立つときだけ
#   wf_ask [--no-context] ID SCHEMA_FILE < 質問本文
#                            答えの JSON を stdout に出す。答えを得られなければ、CLI はその工程の後で 4 で終わる
#   固有の引数は steps/args.sh に置く: 関数 wf_on_arg ARG (受け取ったら 0 を返す) と wf_usage_extra (--help に足す文)。
#                            wf_on_arg には引数が 1 個ずつ渡るので、値は --base=main のように = でつなぐ形で受ける。
#                            値の形は wf_on_arg の中で検査し、合わなければ exit 2 する (工程が進んでから弾かれない)
#   工程の stdout は CLI の stdout にそのまま出る。最後の行を結果の JSON にするため、コマンドの出力は >&2 に回す
#   retry_with で直った param は、その工程の中でしか読めない。後の工程でも使う値は $WF_WORK_DIR に書き残す
#   $SCRIPT_DIR              エントリーポイントのディレクトリ (schemas/ を指すのに使う)
# 低い層 (step / ask が使う。直接呼んでもよい):
#   wf_step ID [--desc 説明] [--skippable] [--param NAME=値 --pattern NAME=正規表現]... -- 関数 [引数...]
#   wf_done JSON
#
# 環境変数: WF_STATE_DIR (.wf)  WF_ASK_TIMEOUT (600)  WF_ASK_RETRIES (2)  WF_RECOVER_MAX (2)  WF_FAIL_STEP
#           WF_ASK_COMMAND  WF_CONTEXT_FILE  WF_RUN_ID  WF_ASK_POLL_INTERVAL (2)

ASK_LIB_VERSION="0.1.0"
ASK_MIN_CLAUDE_VERSION="2.1.132"

: "${WF_STATE_DIR:=.wf}"
: "${WF_ASK_TIMEOUT:=600}"
: "${WF_ASK_RETRIES:=2}"
: "${WF_ASK_POLL_INTERVAL:=2}"
: "${WF_RECOVER_MAX:=2}"
: "${WF_RUN_ID:=$(date +%Y%m%d-%H%M%S)-$$}"

# エントリーポイント (この lib を source したファイル) のディレクトリ
if [ -z "${SCRIPT_DIR:-}" ] && [ -n "${BASH_SOURCE[1]:-}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[1]}")" && pwd)"
fi

ASK_MODE=""
ASK_SPEC=""
ASK_SOURCE=""
ASK_COMMAND=""
ASK_COMMAND_NO_CONTEXT=""
ASK_FIXTURE_DIR=""
_ASK_SEQ=0

# 工程の stderr は記録のためにファイルへ回すので、ライブラリの出力は元の stderr (fd 19) に直接出す
exec 19>&2
_ask_log() { printf '[ask] %s\n' "$*" >&19; }
_ask_err() { printf '[ask] ERROR: %s\n' "$*" >&19; }

# 答えを schema の一部 (type required enum pattern properties additionalProperties:false) で検査する jq
_ask_validate_jq='
def tname: if type == "number" then (if . == floor then "integer" else "number" end) else type end;
def oktype($t): tname as $n | ($t == $n) or ($t == "number" and $n == "integer");
def chk($s; $p):
  . as $v
  | (if ($s.type // null) != null and (oktype($s.type) | not) then "\($p) は \($s.type) にする" else empty end),
    (if ($s.enum // null) != null and (($s.enum | any(. == $v)) | not) then "\($p) は \($s.enum | map(tojson) | join(", ")) のどれかにする" else empty end),
    (if ($s.pattern // null) != null and ($v | type) == "string" and (($v | test($s.pattern)) | not) then "\($p) は正規表現 \($s.pattern) に合う文字列にする" else empty end),
    (if ($v | type) == "object" then
       (($s.required // [])[] | select(. as $k | $v | has($k) | not) | "必須キー \($p).\(.) が無い"),
       (($s.properties // {}) | to_entries[] | . as $e | select($v | has($e.key)) | $v[$e.key] | chk($e.value; "\($p).\($e.key)")),
       (if ($s.additionalProperties // true) == false then ($v | keys[] | select(. as $k | ($s.properties // {}) | has($k) | not) | "\($p) に知らないキー \(.) がある") else empty end)
     else empty end);
. as $a | ($s[0] | .type //= "object") as $sc | $a | chk($sc; "答え")
'

_ask_claude_jq_filter='if (.is_error // false) then error(.result // "claude returned an error") else .result end'

_ask_preset_command() {
  local tools="--allowedTools Read,Grep,Glob"
  case "$1" in
    no-context)
      printf "claude -p --output-format json %s < {PROMPT_FILE} | jq -er '%s' > {OUTPUT_FILE}" \
        "$tools" "$_ask_claude_jq_filter" ;;
    fork)
      printf "claude -p --resume \"\$CLAUDE_CODE_SESSION_ID\" --fork-session --output-format json %s < {PROMPT_FILE} | jq -er '%s' > {OUTPUT_FILE}" \
        "$tools" "$_ask_claude_jq_filter" ;;
    *) return 1 ;;
  esac
}

_ask_require() {
  local c
  for c in "$@"; do
    if ! command -v "$c" >/dev/null 2>&1; then
      _ask_err "$c が見つからない。インストールするか、--ask-command で別の聞き方を指定する"
      return 1
    fi
  done
}

_ask_version_ge() {
  [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n1)" = "$2" ]
}

_ask_can_fork() {
  [ -n "${CLAUDE_CODE_SESSION_ID:-}" ] || return 1
  local v
  v=$(claude --version 2>/dev/null | awk '{print $1}')
  [ -n "$v" ] && _ask_version_ge "$v" "$ASK_MIN_CLAUDE_VERSION"
}

ask_init() {
  local spec="${1:-}"
  if [ -n "$spec" ]; then
    ASK_SOURCE=flag
  elif [ -n "${WF_ASK_COMMAND:-}" ]; then
    spec="$WF_ASK_COMMAND"; ASK_SOURCE=env
  else
    ASK_SOURCE=auto
    if [ -n "${CLAUDE_CODE_SESSION_ID:-}" ] || [ "${CLAUDECODE:-}" = "1" ]; then
      spec="{CLAUDE_DEFAULT}"
    elif [ -t 0 ] && [ -t 2 ]; then
      spec="{HUMAN}"
    else
      _ask_err "agent への聞き方を決められない。--ask-command か WF_ASK_COMMAND を指定する (例: --ask-command='{CLAUDE_DEFAULT}')"
      return 2
    fi
  fi
  ASK_SPEC="$spec"

  case "$spec" in
    "{HUMAN}"|"-")
      ASK_MODE=human ;;
    "{PARENT}")
      ASK_MODE=parent ;;
    "{FIXTURE:"*"}")
      ASK_MODE=fixture
      ASK_FIXTURE_DIR="${spec#\{FIXTURE:}"; ASK_FIXTURE_DIR="${ASK_FIXTURE_DIR%\}}"
      if [ ! -d "$ASK_FIXTURE_DIR" ]; then
        _ask_err "fixture のディレクトリが無い: $ASK_FIXTURE_DIR"; return 2
      fi ;;
    "{CLAUDE_DEFAULT}"|"{CLAUDE_FORK}"|"{CLAUDE_NO_CONTEXT}")
      ASK_MODE=command
      _ask_require claude jq || return 2
      ASK_COMMAND_NO_CONTEXT=$(_ask_preset_command no-context)
      if [ "$spec" = "{CLAUDE_NO_CONTEXT}" ]; then
        ASK_COMMAND="$ASK_COMMAND_NO_CONTEXT"
      elif _ask_can_fork; then
        ASK_COMMAND=$(_ask_preset_command fork)
      elif [ "$spec" = "{CLAUDE_FORK}" ]; then
        _ask_err "fork できない。CLAUDE_CODE_SESSION_ID が無いか、claude が $ASK_MIN_CLAUDE_VERSION より古い"
        return 2
      else
        _ask_log "呼び出し元のセッションを fork できないので、文脈なしで聞く (CLAUDE_CODE_SESSION_ID が無いか claude が古い)"
        ASK_COMMAND="$ASK_COMMAND_NO_CONTEXT"
      fi ;;
    "{"*"}")
      _ask_err "知らないプリセット: $spec (使えるもの: {CLAUDE_DEFAULT} {CLAUDE_FORK} {CLAUDE_NO_CONTEXT} {HUMAN} {PARENT} {FIXTURE:dir})"
      return 2 ;;
    *)
      ASK_MODE=command
      ASK_COMMAND="$spec"; ASK_COMMAND_NO_CONTEXT="$spec" ;;
  esac

  if [ "$ASK_MODE" = command ] && [[ "$ASK_COMMAND" != *"{OUTPUT_FILE}"* ]]; then
    _ask_err "ask-command に {OUTPUT_FILE} が無い。答えの JSON を {OUTPUT_FILE} に書くコマンドにする"
    return 2
  fi
  _ask_require jq || return 2
  mkdir -p "$WF_STATE_DIR/asks/$WF_RUN_ID"
  _ask_log "mode=$ASK_MODE source=$ASK_SOURCE spec=$ASK_SPEC run=$WF_RUN_ID"
  if [ "$ASK_MODE" = command ]; then _ask_log "command: $ASK_COMMAND"; fi
  return 0
}

ask_presets() {
  printf '{CLAUDE_DEFAULT}     呼び出し元セッションを fork できれば {CLAUDE_FORK}、できなければ {CLAUDE_NO_CONTEXT}\n'
  printf '{CLAUDE_FORK}        %s\n' "$(_ask_preset_command fork)"
  printf '{CLAUDE_NO_CONTEXT}  %s\n' "$(_ask_preset_command no-context)"
  printf '{HUMAN}              端末で人に聞く (-- でも同じ)\n'
  printf '{PARENT}             ASK 行を出し、呼び出し元の agent が out.json を書くのを待つ\n'
  printf '{FIXTURE:dir}        dir/ID.json を答えとして返す (テスト用)\n'
}

_ask_timeout() {
  if command -v timeout >/dev/null 2>&1; then
    timeout "$WF_ASK_TIMEOUT" "$@"
  elif command -v gtimeout >/dev/null 2>&1; then
    gtimeout "$WF_ASK_TIMEOUT" "$@"
  else
    "$@"
  fi
}

_ask_build_prompt() {
  local dir="$1" feedback="$2"
  cat <<'EOF'
あなたは workflow script から呼び出された回答役の agent である。
- ワークフローや script を自分で実行しない。下の質問に答えることだけが仕事である
- 必要ならファイルを読んでよいが、ファイルを変更しない
- 答えは下の JSON Schema に合う JSON だけを出力する。説明文やコードフェンスは付けない
EOF
  if [ -n "${WF_CONTEXT_FILE:-}" ] && [ -r "$WF_CONTEXT_FILE" ]; then
    printf '\n## 背景\n\n'
    cat "$WF_CONTEXT_FILE"
  fi
  printf '\n## 質問\n\n'
  cat "$dir/question.md"
  printf '\n## 答えの JSON Schema\n\n'
  cat "$dir/schema.json"
  if [ -n "$feedback" ]; then
    printf '\n## 前回の答えの問題\n\n%s\n' "$feedback"
  fi
}

_ask_subst() {
  local tmpl="$1" dir="$2" id="$3" q
  q=$(printf '%q' "$dir/prompt.md");  tmpl="${tmpl//\{PROMPT_FILE\}/$q}"
  q=$(printf '%q' "$dir/schema.json"); tmpl="${tmpl//\{SCHEMA_FILE\}/$q}"
  q=$(printf '%q' "$dir/out.json");    tmpl="${tmpl//\{OUTPUT_FILE\}/$q}"
  q=$(printf '%q' "$dir");             tmpl="${tmpl//\{ASK_DIR\}/$q}"
  tmpl="${tmpl//\{ASK_ID\}/$id}"
  printf '%s' "$tmpl"
}

_ask_dispatch() {
  local dir="$1" id="$2" no_context="$3"
  case "$ASK_MODE" in
    command)
      local tmpl="$ASK_COMMAND" cmd
      if [ "$no_context" = 1 ]; then tmpl="$ASK_COMMAND_NO_CONTEXT"; fi
      cmd=$(_ask_subst "$tmpl" "$dir" "$id")
      _ask_timeout bash -o pipefail -c "$cmd" </dev/null >"$dir/command.log" 2>&1 ;;
    fixture)
      if [ "$id" = "_preflight" ]; then
        printf '{"ok": true}\n' > "$dir/out.json"
      elif [ -r "$ASK_FIXTURE_DIR/$id.json" ]; then
        cp "$ASK_FIXTURE_DIR/$id.json" "$dir/out.json"
      else
        _ask_err "fixture が無い: $ASK_FIXTURE_DIR/$id.json"; return 1
      fi ;;
    human)
      if ! { true >/dev/tty; } 2>/dev/null; then _ask_err "端末が無いので人に聞けない"; return 1; fi
      {
        printf '\n===== 質問 (%s) =====\n' "$id"
        cat "$dir/prompt.md"
        printf '\n答えの JSON を 1 行で入力する: '
      } >/dev/tty
      local line
      IFS= read -r line </dev/tty || return 1
      printf '%s\n' "$line" > "$dir/out.json" ;;
    parent)
      printf '%s\n' "$$" > "$dir/pending"
      printf 'ASK %s: %s を読み、答えの JSON を %s に書く\n' "$id" "$dir/prompt.md" "$dir/out.json" >&19
      local waited=0
      while [ "$waited" -lt "$WF_ASK_TIMEOUT" ]; do
        if [ -s "$dir/out.json" ] && jq -e . "$dir/out.json" >/dev/null 2>&1; then
          rm -f "$dir/pending"; return 0
        fi
        sleep "$WF_ASK_POLL_INTERVAL"
        waited=$((waited + WF_ASK_POLL_INTERVAL))
      done
      rm -f "$dir/pending"
      return 1 ;;
  esac
}

# 回答を answer.json に正規化して検証する。問題があれば理由を stdout に出して 1 を返す
_ask_check_answer() {
  local dir="$1"
  if [ ! -s "$dir/out.json" ]; then
    echo "答えが空だった。JSON だけを出力する"; return 1
  fi
  if jq -e . "$dir/out.json" >/dev/null 2>&1; then
    jq . "$dir/out.json" > "$dir/answer.json"
  elif sed '/^[[:space:]]*```/d' "$dir/out.json" | jq -e . >/dev/null 2>&1; then
    sed '/^[[:space:]]*```/d' "$dir/out.json" | jq . > "$dir/answer.json"
  else
    echo "答えが JSON として読めなかった。説明文を付けず JSON だけを出力する"; return 1
  fi
  local problems
  problems=$(jq -r --slurpfile s "$dir/schema.json" "$_ask_validate_jq" "$dir/answer.json")
  if [ -n "$problems" ]; then
    printf '%s\n' "$problems"; return 1
  fi
  return 0
}

ask_agent() {
  local no_context=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --no-context) no_context=1; shift ;;
      --) shift; break ;;
      -*) _ask_err "ask_agent: 知らないオプション $1"; return 2 ;;
      *) break ;;
    esac
  done
  local id="${1:-}" schema_file="${2:-}"
  if [ -z "$ASK_MODE" ]; then _ask_err "ask_agent より先に ask_init を呼ぶ"; return 2; fi
  if ! [[ "$id" =~ ^[A-Za-z0-9_.-]+$ ]]; then _ask_err "ask_agent: ID は英数字と _ . - だけにする: '$id'"; return 2; fi
  if [ ! -r "$schema_file" ] || ! jq -e . "$schema_file" >/dev/null 2>&1; then
    _ask_err "ask_agent: schema ファイルが無いか JSON として読めない: $schema_file"; return 2
  fi

  # $(...) の中から呼ばれても連番が重ならないよう、既存の記録の数から決める
  _ASK_SEQ=$(( $(find "$WF_STATE_DIR/asks/$WF_RUN_ID" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l) + 1 ))
  local dir
  dir="$WF_STATE_DIR/asks/$WF_RUN_ID/$(printf '%03d' "$_ASK_SEQ")-$id"
  mkdir -p "$dir"
  dir=$(cd "$dir" && pwd)
  rm -f "$dir"/*
  cp "$schema_file" "$dir/schema.json"
  cat > "$dir/question.md"

  local attempt=0 feedback=""
  while [ "$attempt" -le "$WF_ASK_RETRIES" ]; do
    attempt=$((attempt + 1))
    _ask_build_prompt "$dir" "$feedback" > "$dir/prompt.md"
    rm -f "$dir/out.json" "$dir/answer.json"
    if _ask_dispatch "$dir" "$id" "$no_context"; then
      if feedback=$(_ask_check_answer "$dir"); then
        _ask_log "answered: $id ($dir)"
        cat "$dir/answer.json"
        return 0
      fi
    else
      feedback="前回は答えを受け取れなかった (コマンドの失敗かタイムアウト)"
    fi
    _ask_log "attempt $attempt failed: $id: $(printf '%s' "$feedback" | tr '\n' ' ')"
  done
  _ask_err "agent から有効な答えを得られなかった: $id (記録: $dir)"
  return 4
}

ask_preflight() {
  case "$ASK_MODE" in
    human|parent) _ask_log "preflight: mode=$ASK_MODE なので省略"; return 0 ;;
  esac
  local schema
  schema=$(mktemp)
  printf '{"type":"object","required":["ok"],"properties":{"ok":{"enum":[true]}}}\n' > "$schema"
  if WF_ASK_RETRIES=0 ask_agent --no-context _preflight "$schema" \
      <<<'疎通確認である。{"ok": true} とだけ答える。' >/dev/null; then
    rm -f "$schema"
    _ask_log "preflight: OK"
    return 0
  fi
  rm -f "$schema"
  _ask_err "preflight: ask-command が動かない。$WF_STATE_DIR/asks/$WF_RUN_ID/*-_preflight/command.log を見る"
  return 4
}

# ---- エントリーポイント向けの API ----

_WF_STEP_SEQ=0

_wf_usage() {
  cat <<'USAGE'
Options:
  --ask-command=CMD   agent への聞き方。省略時は実行環境から自動で選ぶ
                      プリセット: {CLAUDE_DEFAULT} {CLAUDE_FORK} {CLAUDE_NO_CONTEXT} {HUMAN} {PARENT} {FIXTURE:dir}
                      独自コマンド: {PROMPT_FILE} を読み、答えの JSON を {OUTPUT_FILE} に書くコマンド
  --context-file=FILE 毎回の質問に付ける背景 (ユーザの意図、ここまでに決まったこと)
  --state-dir=DIR     状態とログの置き場 (既定: .wf)
  --list-presets      プリセットの展開後のコマンドを表示して終了
  -h, --help          この説明を表示

Exit codes:
  0 完了 / 1 エラー / 2 使い方の誤り / 4 agent から有効な答えを得られなかった / 5 ワークフローの直しが要る
USAGE
}

wf_setup() {
  local spec="" _wf_f
  if [ -n "${SCRIPT_DIR:-}" ] && [ -d "$SCRIPT_DIR/steps" ]; then
    for _wf_f in "$SCRIPT_DIR"/steps/*.sh; do
      # shellcheck disable=SC1090
      if [ -f "$_wf_f" ]; then source "$_wf_f"; fi
    done
  fi
  while [ $# -gt 0 ]; do
    case "$1" in
      --ask-command=*)  spec="${1#*=}" ;;
      --ask-command)    shift; spec="${1:-}" ;;
      --context-file=*) export WF_CONTEXT_FILE="${1#*=}" ;;
      --context-file)   shift; export WF_CONTEXT_FILE="${1:-}" ;;
      --state-dir=*)    export WF_STATE_DIR="${1#*=}" ;;
      --state-dir)      shift; export WF_STATE_DIR="${1:-}" ;;
      --list-presets)   ask_presets; exit 0 ;;
      -h|--help)
        echo "Usage: $(basename "$0") [options]"
        if declare -F wf_usage_extra >/dev/null; then wf_usage_extra; fi
        _wf_usage; exit 0 ;;
      *)
        if declare -F wf_on_arg >/dev/null && wf_on_arg "$1"; then :; else
          _ask_err "知らない引数: $1 (--help で使い方を見る)"; exit 2
        fi ;;
    esac
    shift
  done
  ask_init "$spec" || exit 2
  ask_preflight || exit 4
  WF_WORK_DIR="$WF_STATE_DIR/work"
  mkdir -p "$WF_WORK_DIR" "$WF_STATE_DIR/steps/$WF_RUN_ID"
  rm -f "$WF_STATE_DIR/.ask-failed" "$WF_STATE_DIR/.ask-in-script-step" "$WF_WORK_DIR/result.json"
  export WF_WORK_DIR
}

wf_ask() {
  if [ "${_WF_KIND:-}" = script ]; then
    : > "$WF_STATE_DIR/.ask-in-script-step"
    return 2
  fi
  local rc=0
  ask_agent "$@" || rc=$?
  if [ "$rc" != 0 ]; then : > "$WF_STATE_DIR/.ask-failed"; fi
  return "$rc"
}

wf_done() {
  jq -c . <<<"$1"
  exit 0
}

finish() {
  if [ $# -gt 0 ]; then wf_done "$1"; fi
  if [ -s "$WF_WORK_DIR/result.json" ]; then wf_done "$(cat "$WF_WORK_DIR/result.json")"; fi
  wf_done '{"status":"done"}'
}

# step_<ID>_meta の中で呼ぶ宣言
desc()      { _WF_M_DESC="${1:-}"; }
skippable() { _WF_M_SKIP=1; }
param() {
  if [ $# -ne 3 ]; then _ask_err "param は「param NAME 値 '正規表現'」の 3 つで書く (渡されたのは $# 個: $*)"; exit 2; fi
  _WF_M_PARAMS+=(--param "$1=$2" --pattern "$1=$3")
}

_wf_flow_step() {
  local kind="$1" id="${2:-}"
  if [ $# -ne 2 ]; then _ask_err "工程は「step ID」「ask ID」の形で書く (説明や params は steps/ の step_<ID>_meta に置く): $*"; exit 2; fi
  local fn="step_${id//[-.]/_}"
  if ! declare -F "$fn" >/dev/null; then
    _ask_err "工程 $id: 関数 $fn が無い。${SCRIPT_DIR:-scripts}/steps/$id.sh に定義する"; exit 2
  fi
  _WF_M_DESC="" _WF_M_SKIP=0 _WF_M_PARAMS=()
  if declare -F "${fn}_meta" >/dev/null; then "${fn}_meta"; fi
  local -a opts=(--desc "$_WF_M_DESC")
  if [ "$_WF_M_SKIP" = 1 ]; then opts+=(--skippable); fi
  _WF_KIND="$kind" wf_step "$id" "${opts[@]}" ${_WF_M_PARAMS[@]+"${_WF_M_PARAMS[@]}"} -- "$fn"
}
step() { _wf_flow_step script "$@"; }
ask()  { _wf_flow_step ask "$@"; }

_wf_recover_schema() {
  # $1: actions (空白区切り) $2: params の名前 (空白区切り) $3: params の正規表現 (改行区切り、名前と同順)
  jq -n --arg actions "$1" --arg names "$2" --arg patterns "$3" '
    ($names | split(" ") | map(select(. != ""))) as $n
    | ($patterns | split("\n")) as $p
    | {type: "object", required: ["action", "reason"],
       properties: ({
         action: {enum: ($actions | split(" "))},
         reason: {type: "string"},
         fix_hint: {type: "string"}
       } + (if ($n | length) > 0 then
             {params: {type: "object", additionalProperties: false,
                       properties: ([range(0; $n | length) | {($n[.]): {type: "string", pattern: $p[.]}}] | add)}}
           else {} end))}'
}

wf_step() {
  local id="${1:-}" desc="" skippable=0
  shift || true
  if ! [[ "$id" =~ ^[A-Za-z0-9_.-]+$ ]]; then _ask_err "wf_step: 工程 ID は英数字と _ . - だけにする: '$id'"; exit 2; fi
  local -a pnames=() pvals=() ppats=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --desc) shift; desc="${1:-}" ;;
      --skippable) skippable=1 ;;
      --param)
        shift
        if ! [[ "${1%%=*}" =~ ^[A-Z][A-Z0-9_]*$ ]]; then _ask_err "wf_step $id: --param の名前は英大文字・数字・_ にする: '${1%%=*}'"; exit 2; fi
        pnames+=("${1%%=*}"); pvals+=("${1#*=}") ;;
      --pattern)
        shift; ppats+=("${1#*=}") ;;
      --) shift; break ;;
      *) _ask_err "wf_step $id: 知らないオプション $1 (関数の前に -- を置く)"; exit 2 ;;
    esac
    shift
  done
  local fn="${1:-}"
  shift || true
  if ! declare -F "$fn" >/dev/null; then _ask_err "wf_step $id: 関数 '$fn' が無い (steps/ のファイルを source したか)"; exit 2; fi
  if [ "${#ppats[@]}" -ne "${#pnames[@]}" ]; then _ask_err "wf_step $id: --param ごとに --pattern を 1 つ書く"; exit 2; fi
  local i
  for i in "${!pnames[@]}"; do
    if ! printf '%s' "${pvals[$i]}" | grep -Eq -- "${ppats[$i]}"; then
      _ask_err "wf_step $id: --param ${pnames[$i]} の値 '${pvals[$i]}' が --pattern ${ppats[$i]} に合わない"; exit 2
    fi
  done

  _WF_STEP_SEQ=$((_WF_STEP_SEQ + 1))
  local sdir
  sdir="$WF_STATE_DIR/steps/$WF_RUN_ID/$(printf '%03d' "$_WF_STEP_SEQ")-$id"
  mkdir -p "$sdir"
  local attempt=0 consults=0 rc log answer action plist actions patterns_nl names_sp nv
  while true; do
    attempt=$((attempt + 1))
    log="$sdir/attempt-$attempt.log"
    _ask_log "step $id (attempt $attempt)"
    if [ "${WF_FAIL_STEP:-}" = "$id" ] && [ "$attempt" = 1 ]; then
      echo "injected failure (WF_FAIL_STEP=$id)" > "$log"; rc=1
    else
      set +e
      (
        set -e
        for i in "${!pnames[@]}"; do export "WF_PARAM_${pnames[$i]}=${pvals[$i]}"; done
        export _WF_KIND="${_WF_KIND:-}"
        "$fn" "$@"
      ) 2>"$log"
      rc=$?
      set -e
    fi
    cat "$log" >&2
    if [ -e "$WF_STATE_DIR/.ask-in-script-step" ]; then
      echo failed > "$sdir/status"
      _ask_err "工程 $id は step なのに wf_ask を呼んだ。エントリーポイントで「ask $id」と書く"; exit 2
    fi
    if [ -e "$WF_STATE_DIR/.ask-failed" ]; then
      echo failed > "$sdir/status"
      _ask_err "工程 $id で agent から有効な答えを得られなかった"; exit 4
    fi
    if [ "$rc" = 0 ]; then echo done > "$sdir/status"; return 0; fi

    if [ "$consults" -ge "$WF_RECOVER_MAX" ]; then
      echo failed > "$sdir/status"
      _ask_err "工程 $id が失敗し、相談の上限 ($WF_RECOVER_MAX 回) に達した (記録: $sdir)"; exit 1
    fi
    consults=$((consults + 1))
    actions="retry abort fix_workflow"
    if [ "${#pnames[@]}" -gt 0 ]; then actions="retry retry_with abort fix_workflow"; fi
    if [ "$skippable" = 1 ]; then actions="$actions skip"; fi
    names_sp=""; patterns_nl=""; plist=""
    for i in "${!pnames[@]}"; do
      names_sp="$names_sp ${pnames[$i]}"
      patterns_nl="$patterns_nl${ppats[$i]}"$'\n'
      plist="$plist- ${pnames[$i]} = '${pvals[$i]}' (許す形: ${ppats[$i]})"$'\n'
    done
    _wf_recover_schema "$actions" "$names_sp" "${patterns_nl%$'\n'}" > "$sdir/recover-schema.json"
    answer=$(ask_agent "recover-$id" "$sdir/recover-schema.json" <<RECOVER
ワークフローの工程が失敗した。どうするかを決める。

- 工程: $id
- 何をする工程か: ${desc:-(説明なし)}
- 何回目の実行か: $attempt (相談はあと $((WF_RECOVER_MAX - consults)) 回)
- 失敗した処理: $fn $*
- 終了コード: $rc
- 作業ディレクトリ: $WF_WORK_DIR
- 変えてよい値 (params):
${plist:-  (なし)}

### stderr の末尾

\`\`\`
$(tail -n 50 "$log")
\`\`\`

### 選べる action

- retry: 同じ値でやり直す (一時的な失敗のとき)
- retry_with: params を変えてやり直す (値が原因のとき。params に変える値を書く)
- skip: この工程を飛ばす (飛ばしてよい工程のときだけ選べる)
- abort: ワークフローを止める (続けても意味がないとき)
- fix_workflow: ワークフローの script を直す必要がある (前提の想定違い・バグ)。fix_hint に直し方を書く
RECOVER
    ) || { echo failed > "$sdir/status"; _ask_err "工程 $id の相談で agent から有効な答えを得られなかった"; exit 4; }
    action=$(jq -r .action <<<"$answer")
    _ask_log "recover $id: $action ($(jq -r .reason <<<"$answer"))"
    case "$action" in
      retry) ;;
      retry_with)
        for i in "${!pnames[@]}"; do
          nv=$(jq -r --arg k "${pnames[$i]}" '.params[$k] // empty' <<<"$answer")
          if [ -n "$nv" ]; then pvals[$i]="$nv"; fi
        done ;;
      skip)
        echo skipped > "$sdir/status"; echo "[step] skipped $id" >&19; return 0 ;;
      abort)
        echo failed > "$sdir/status"; _ask_err "工程 $id: agent が中断を選んだ"; exit 1 ;;
      fix_workflow)
        echo failed > "$sdir/status"
        jq -n --arg step "$id" --arg error "$(tail -n 50 "$log")" --argjson a "$answer" \
          '{step: $step, error: $error, reason: $a.reason, fix_hint: ($a.fix_hint // "")}' > "$WF_STATE_DIR/diagnosis.json"
        echo "NEEDS_FIX $(cd "$WF_STATE_DIR" && pwd)/diagnosis.json" >&19
        exit 5 ;;
    esac
  done
}
