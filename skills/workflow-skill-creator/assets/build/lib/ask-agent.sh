# shellcheck shell=bash
# ask-agent.sh: ワークフロー CLI から agent に質問するためのライブラリ。
# workflow-skill-creator が生成する skill の scripts/lib/ にコピーして source する。
# このファイルは手で編集しない。更新は scaffold.sh --update-lib で行う。
#
# 公開関数:
#   ask_init [聞き方]        聞き方を決める (引数 > WF_ASK_COMMAND > 自動判定)
#   ask_preflight            疎通確認。動かなければ非 0
#   ask_agent [--no-context] ID SCHEMA_FILE < 質問本文
#                            答えの JSON を stdout に出す。失敗したら 4 を返す
#   ask_presets              プリセットの展開後のコマンドを表示する
#
# 環境変数:
#   WF_STATE_DIR (.wf)  WF_ASK_TIMEOUT (600)  WF_ASK_RETRIES (2)
#   WF_ASK_COMMAND  WF_CONTEXT_FILE  WF_RUN_ID  WF_ASK_POLL_INTERVAL (2)

ASK_LIB_VERSION="0.1.0"
ASK_MIN_CLAUDE_VERSION="2.1.132"

: "${WF_STATE_DIR:=.wf}"
: "${WF_ASK_TIMEOUT:=600}"
: "${WF_ASK_RETRIES:=2}"
: "${WF_ASK_POLL_INTERVAL:=2}"
: "${WF_RUN_ID:=$(date +%Y%m%d-%H%M%S)-$$}"

ASK_MODE=""
ASK_SPEC=""
ASK_SOURCE=""
ASK_COMMAND=""
ASK_COMMAND_NO_CONTEXT=""
ASK_FIXTURE_DIR=""
_ASK_SEQ=0

_ask_log() { printf '[ask] %s\n' "$*" >&2; }
_ask_err() { printf '[ask] ERROR: %s\n' "$*" >&2; }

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
      printf 'ASK %s: %s を読み、答えの JSON を %s に書く\n' "$id" "$dir/prompt.md" "$dir/out.json" >&2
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
  problems=$(jq -r --slurpfile s "$dir/schema.json" '
    . as $a | ($s[0]) as $sc
    | if (($sc.type // "object") == "object") and (($a | type) != "object") then
        "答えが JSON object ではない"
      else
        ( ($sc.required // [])[] | select(. as $k | ($a | has($k)) | not) | "必須キー \(.) が無い" ),
        ( ($sc.properties // {}) | to_entries[] | . as $e
          | select($e.value.enum != null and ($a | has($e.key)))
          | select(($e.value.enum | any(. == $a[$e.key])) | not)
          | "\($e.key) は \($e.value.enum | map(tojson) | join(", ")) のどれかにする" )
      end' "$dir/answer.json")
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

  _ASK_SEQ=$((_ASK_SEQ + 1))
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
