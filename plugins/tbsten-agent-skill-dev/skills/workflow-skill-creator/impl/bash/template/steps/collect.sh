# collect: 対象の Markdown を列挙する (TODO: 実際の処理に置き換える)
step_collect_meta() {
  desc  "対象の Markdown を列挙する"
  param LIMIT 20 '^[0-9]+$'
}

step_collect() {
  find . -maxdepth 1 -type f -name '*.md' | sort | head -n "$WF_PARAM_LIMIT" > "$WF_WORK_DIR/targets.txt"
  echo "[collect] $(wc -l < "$WF_WORK_DIR/targets.txt" | tr -d ' ') files" >&2
  if no_targets; then echo '{"status": "done", "file": null}' > "$WF_WORK_DIR/result.json"; fi
}

# フローの分岐に使う条件。値を作る工程のファイルに置く
no_targets() { [ ! -s "$WF_WORK_DIR/targets.txt" ]; }
