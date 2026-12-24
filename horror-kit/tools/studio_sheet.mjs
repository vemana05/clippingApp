// Small stills of every scene at its start, middle and end. Used by films.py --stills.
import fs from "fs"; import path from "path"; import {bundle} from "@remotion/bundler"; import {renderStill, selectComposition} from "@remotion/renderer";
const [,, propsFile, out] = process.argv, inputProps = JSON.parse(fs.readFileSync(propsFile, "utf8")), browserExecutable = process.env.STUDIO_BROWSER || null;
const serveUrl = await bundle({entryPoint: path.resolve("src/Root.tsx")}), composition = await selectComposition({serveUrl, id: "Studio", inputProps, browserExecutable});
for (const [name, u] of [["start", 0.12], ["middle", 0.5], ["end", 0.9]]) {
  fs.mkdirSync(path.join(out, name), {recursive: true}); let n = 0;
  for (const s of inputProps.sections) await renderStill({serveUrl, composition, inputProps, browserExecutable, imageFormat: "jpeg", scale: 0.3, frame: Math.round(s.start + u * (s.end - s.start)), output: path.join(out, name, `${String(n++).padStart(2, "0")}.jpg`)});
}
process.exit(0);
