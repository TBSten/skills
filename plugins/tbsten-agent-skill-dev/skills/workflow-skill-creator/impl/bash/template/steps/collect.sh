# collect: 対象の Markdown を列挙する (TODO: 実際の処理に置き換える)
step_collect() {
  find . -maxdepth 1 -type f -name '*.md' | sort | head -n "$WF_PARAM_LIMIT" > "$WF_WORK_DIR/targets.txt"
  echo "[collect] $(wc -l < "$WF_WORK_DIR/targets.txt" | tr -d ' ') files" >&2
}
