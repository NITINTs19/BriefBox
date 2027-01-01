// Bundles the React app into dist/. File names carry a hash so browsers never use an old copy.
import { build } from "esbuild";
import { readFileSync, writeFileSync, rmSync, mkdirSync } from "node:fs";

rmSync("dist", { recursive: true, force: true });
mkdirSync("dist", { recursive: true });
const result = await build({
  entryPoints: ["frontend_pavithra/src/main.tsx"], bundle: true, minify: true, outdir: "dist/assets", entryNames: "[name]-[hash]",
  jsx: "automatic", target: "es2020", metafile: true, loader: { ".woff": "file" }, assetNames: "[name]-[hash]", publicPath: "/assets", define: { "process.env.NODE_ENV": '"production"' },
});
const files = Object.keys(result.metafile.outputs).map((f) => f.replace("dist", ""));
const html = readFileSync("frontend_pavithra/index.html", "utf8")
  .replace("%CSS%", files.find((f) => f.endsWith(".css"))).replace("%JS%", files.find((f) => f.includes("main-") && f.endsWith(".js")));
writeFileSync("dist/index.html", html);
console.log("built", files.join(" "));
