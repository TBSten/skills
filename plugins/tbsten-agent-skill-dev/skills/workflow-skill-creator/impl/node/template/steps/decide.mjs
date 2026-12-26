// decide: agent に判断を聞く (TODO: 質問と schema を置き換える)
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { ask, workDir } from "../lib/wf.mjs";

const SCHEMA = fileURLToPath(new URL("../schemas/decide-example.json", import.meta.url));

export const desc = "最初に整理するファイルを agent に選ばせる";

export function run() {
  const answer = ask("decide-example", SCHEMA, `${path.join(workDir(), "targets.txt")} に並んだファイルを読み、どれを最初に整理すべきか 1 つ選ぶ。
選んだ理由を 1 文で書く。
`);
  fs.writeFileSync(path.join(workDir(), "decision.json"), JSON.stringify(answer));
}
