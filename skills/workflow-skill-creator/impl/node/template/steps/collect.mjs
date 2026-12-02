// collect: 対象の Markdown を列挙する (TODO: 実際の処理に置き換える)
import fs from "node:fs";
import path from "node:path";
import { workDir } from "../lib/wf.mjs";

export function run(params) {
  const targets = fs.readdirSync(".").filter((f) => f.endsWith(".md")).sort().slice(0, Number(params.LIMIT)).map((f) => `./${f}`);
  fs.writeFileSync(path.join(workDir(), "targets.txt"), targets.map((t) => `${t}\n`).join(""));
  process.stderr.write(`[collect] ${targets.length} files\n`);
}
