// apply: 決まった内容を反映する (TODO: 実際の処理に置き換える)
import fs from "node:fs";
import path from "node:path";
import { workDir } from "../lib/wf.mjs";

export const desc = "選んだファイルを報告する";

export function run() {
  const decision = JSON.parse(fs.readFileSync(path.join(workDir(), "decision.json"), "utf8"));
  process.stderr.write(`[apply] chosen: ${decision.file}\n`);
  return { status: "done", file: decision.file, priority: decision.priority };
}
