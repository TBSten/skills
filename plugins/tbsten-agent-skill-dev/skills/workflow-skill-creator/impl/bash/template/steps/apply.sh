# apply: 決まった内容を反映する (TODO: 実際の処理に置き換える)
step_apply_meta() {
  desc "選んだファイルを報告する"
}

step_apply() {
  jq -c '{status: "done", file: .file, priority: .priority}' "$WF_WORK_DIR/decision.json" > "$WF_WORK_DIR/result.json"
  echo "[apply] chosen: $(jq -r .file "$WF_WORK_DIR/result.json")" >&2
}
