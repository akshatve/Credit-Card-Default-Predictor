// Checks that the website's JavaScript gives the same risks as the Python model.
// Run with: node website_data/check_website.mjs

import { readFileSync } from "node:fs";

function readFile(path) {
  return readFileSync(new URL(path, import.meta.url), "utf8");
}

// The website files aren't modules, so run them together and return what we need
const websiteCode = readFile("../docs/data/model.js") + readFile("../docs/js/risk.js");
const { MODEL, calculateRisk } = new Function(websiteCode + "return { MODEL, calculateRisk };")();

const expected = JSON.parse(readFile("./expected_risks.json"));
let largestDifference = 0;

expected.rows.forEach((inputs, i) => {
  const { risk } = calculateRisk(MODEL, inputs);
  largestDifference = Math.max(largestDifference, Math.abs(risk - expected.p[i]));
});

console.log(`Checked ${expected.rows.length} customers. Largest difference: ${largestDifference}`);
if (largestDifference > 0.0001) {
  console.log("The website and Python don't match!");
  process.exit(1);
}
