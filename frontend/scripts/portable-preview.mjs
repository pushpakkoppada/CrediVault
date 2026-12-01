// Provide a double-click preview alongside the source. Pack media into the portable artifact at build time.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const index = readFileSync(resolve(dist, "index.html"), "utf8");
const script = /<script\b[^>]*\bsrc="([^"]+)"[^>]*><\/script>/;
const stylesheet = /<link\b[^>]*\brel="stylesheet"[^>]*\bhref="([^"]+)"[^>]*>/;
const entry = index.match(script);
const style = index.match(stylesheet);
if (!entry || !style) throw new Error("Expected a Vite entry script and stylesheet in dist/index.html.");

let javascript = readFileSync(resolve(dist, entry[1]), "utf8").replace(/<\/script/gi, "<\\/script");
for (const [name, mime] of [
  ["credivault-intro.mp4", "video/mp4"],
  ["credivault-horizontal.png", "image/png"],
  ["credivault-stacked.png", "image/png"],
  ["credimate-robot.png", "image/png"],
]) {
  const path = `./brand/${name}`;
  if (!javascript.includes(path)) throw new Error(`Missing brand asset reference: ${path}`);
  const bytes = readFileSync(resolve(dist, path));
  javascript = javascript.replaceAll(path, `data:${mime};base64,${bytes.toString("base64")}`);
}
const cssPath = resolve(dist, style[1]);
const css = readFileSync(cssPath, "utf8").replace(
  /url\(\s*["']?([^)"']+\.woff2)["']?\s*\)/g,
  (_, font) => `url(data:font/woff2;base64,${readFileSync(resolve(dirname(cssPath), font)).toString("base64")})`,
);
const html = index.replace("<head>", '<head><meta name="credivault-portable" content="true">')
  .replace(script, () => `<script type="module">${javascript}</script>`)
  .replace(stylesheet, () => `<style>${css}</style>`);
writeFileSync(resolve(dist, "../../Open-CrediVault.html"), html);
