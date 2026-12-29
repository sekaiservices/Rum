// Copies the repository's `docs/` folder into `website/.generated/docs` and
// adds a `title` frontmatter field (from the first `# heading`) to every page.
// Starlight needs a frontmatter title, but the GitHub docs use plain headings.
import fs from "node:fs";
import path from "node:path";

const website = path.resolve(import.meta.dirname, "..");
const source = path.resolve(website, "../docs");
const target = path.resolve(website, ".generated/docs");

fs.rmSync(target, { recursive: true, force: true });
fs.mkdirSync(target, { recursive: true });

function collectFiles(dir) {
  const files = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) files.push(...collectFiles(full));
    else files.push(full);
  }
  return files;
}

function addFrontmatter(content, fallback) {
  if (/^---\r?\n/.test(content)) return content; // already has frontmatter
  const lines = content.split(/\r?\n/);
  let inFence = false;
  let title = null;
  let titleIndex = -1;
  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    if (/^\s*(```|~~~)/.test(line)) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;
    const match = line.match(/^#\s+(.+?)\s*#*\s*$/);
    if (match) {
      title = match[1].trim();
      titleIndex = i;
      break;
    }
  }
  if (title === null) title = fallback;
  // Drop the H1: Starlight shows the frontmatter title as the page heading.
  const bodyLines =
    titleIndex === -1
      ? lines
      : [...lines.slice(0, titleIndex), ...lines.slice(titleIndex + 1)];
  return `---\ntitle: ${JSON.stringify(title)}\n---\n\n${bodyLines.join("\n")}`;
}

let pages = 0;
for (const file of collectFiles(source)) {
  const rel = path.relative(source, file);
  const dest = path.join(target, rel.replace(/\.mdx$/i, ".md"));
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  const ext = path.extname(file).toLowerCase();
  if (ext === ".md" || ext === ".mdx") {
    let content = fs.readFileSync(file, "utf8").replace(/^\uFEFF/, "");
    // The docs are plain Markdown with some HTML, not MDX components. Write
    // them as `.md` so Astro's Markdown pipeline handles the HTML.
    content = content.replace(/^(\s*```)python3\b/gm, "$1python");
    const fallback = path.basename(rel, ext).replace(/[-_]/g, " ");
    const out = addFrontmatter(content, fallback);
    fs.writeFileSync(dest, out, "utf8");
    pages += 1;
  } else if (ext !== ".py") {
    fs.copyFileSync(file, dest);
  }
}

console.log(`Prepared ${pages} docs pages in ${path.relative(website, target)}`);
