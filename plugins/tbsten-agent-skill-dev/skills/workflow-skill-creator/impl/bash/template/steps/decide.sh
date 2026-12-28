# decide: agent に判断を聞く (TODO: 質問と schema を置き換える)
step_decide_meta() {
  desc "最初に整理するファイルを agent に選ばせる"
}

step_decide() {
  local answer
  answer=$(wf_ask decide-example "$SCRIPT_DIR/schemas/decide-example.json" <<EOF
$WF_WORK_DIR/targets.txt に並んだファイルを読み、どれを最初に整理すべきか 1 つ選ぶ。
選んだ理由を 1 文で書く。
EOF
  )
  printf '%s\n' "$answer" > "$WF_WORK_DIR/decision.json"
}
