import { copyFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const target = new URL("../public/ocr/", import.meta.url);
mkdirSync(target, { recursive: true });

for (const [source, filename] of [
  ["tesseract.js/dist/worker.min.js", "worker.min.js"],
  ["tesseract.js-core/tesseract-core-lstm.wasm.js", "tesseract-core-lstm.wasm.js"],
  ["@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz", "eng.traineddata.gz"],
  ["tesseract.js-core/LICENSE", "tesseract-license.txt"],
]) {
  copyFileSync(require.resolve(source), new URL(filename, target));
}
