// Node test loader: resolves `@/` to the frontend root and extensionless
// relative imports to their `.ts`/`.tsx` files so `node --test` can import
// the real frontend modules with type stripping (no bundler needed).
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import fs from "node:fs";

const frontendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const CANDIDATES = ["", ".ts", ".tsx", ".mjs", ".js"];

function tryFile(resolvedPath) {
  for (const suffix of CANDIDATES) {
    const candidate = resolvedPath + suffix;
    try {
      if (fs.statSync(candidate).isFile()) return pathToFileURL(candidate).href;
    } catch { /* try next */ }
  }
  return null;
}

export async function resolve(specifier, context, next) {
  if (specifier.startsWith("@/")) {
    const mapped = tryFile(path.join(frontendDir, specifier.slice(2)));
    if (mapped) return { url: mapped, shortCircuit: true };
  }
  if (specifier.startsWith("./") || specifier.startsWith("../")) {
    const parentPath = context.parentURL && context.parentURL.startsWith("file:")
      ? path.dirname(fileURLToPath(context.parentURL))
      : frontendDir;
    const mapped = tryFile(path.resolve(parentPath, specifier));
    if (mapped) return { url: mapped, shortCircuit: true };
  }
  return next(specifier, context);
}
