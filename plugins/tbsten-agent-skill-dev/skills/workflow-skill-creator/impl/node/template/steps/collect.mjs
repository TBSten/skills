// collect: 対象の Markdown を列挙する (TODO: 実際の処理に置き換える)
import fs from "node:fs";
import path from "node:path";
import { workDir } from "../lib/wf.mjs";

export const desc = "対象の Markdown を列挙する";
export const params = { LIMIT: ["20", "^[0-9]+$"] };

export function run(params) {
  const targets = fs.readdirSync(".").filter((f) => f.endsWith(".md")).sort().slice(0, Number(params.LIMIT)).map((f) => `./${f}`);
  fs.writeFileSync(path.join(workDir(), "targets.txt"), targets.map((t) => `${t}\n`).join(""));
  process.stderr.write(`[collect] ${targets.length} files\n`);
}

// フローの分岐に使う条件。値を作る工程のファイルに置く
export const noTargets = () => fs.readFileSync(path.join(workDir(), "targets.txt"), "utf8").trim() === "";
