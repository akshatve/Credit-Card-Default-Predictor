// Checks that the page's JavaScript gives the same risks as Python.
import { readFileSync } from "node:fs";
const read = (f) => readFileSync(new URL(f, import.meta.url), "utf8");
const { MODEL, score } = new Function(read("../docs/model.js") + read("../docs/risk.js") + "return { MODEL, score };")();
const { rows, p } = JSON.parse(read("./parity.json"));
const worst = Math.max(...rows.map((r, i) => Math.abs(score(MODEL, r).risk - p[i])));
console.log(`${rows.length} customers, largest difference ${worst.toExponential(1)}`);
if (!(worst < 1e-4)) process.exit(1);
