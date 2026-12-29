import path from "node:path";

const REPO_BLOB =
  "https://github.com/breedservices/Rum/blob/master/";

const ALERT_KINDS = new Set([
  "NOTE",
  "TIP",
  "IMPORTANT",
  "WARNING",
  "CAUTION",
]);

const DOCS_ROOT = path.resolve(process.cwd(), ".generated/docs");

function isExternal(url) {
  return /^[a-z][a-z0-9+.-]*:/i.test(url) || url.startsWith("//");
}

function toRoute(relPath, hash) {
  let clean = relPath.split(path.sep).join("/");
  clean = clean.replace(/\.(md|mdx)$/i, "");
  clean = clean.replace(/(^|\/)index$/i, "");
  const route = clean ? `/${clean}/` : "/";
  return hash ? `${route}#${hash}` : route;
}

/**
 * Rewrites relative `.md` / `.mdx` links in the docs to site routes, so the
 * same links work on GitHub and on the website.
 */
export function rewriteLinks() {
  return (tree, file) => {
    const source = file.path;
    if (!source) return;

    const visit = (node) => {
      if (node.type === "link" && typeof node.url === "string") {
        const url = node.url;
        if (!isExternal(url) && !url.startsWith("#")) {
          const hashIndex = url.indexOf("#");
          const target = hashIndex === -1 ? url : url.slice(0, hashIndex);
          const hash = hashIndex === -1 ? "" : url.slice(hashIndex + 1);

          if (/\.(md|mdx)$/i.test(target)) {
            const resolved = path.resolve(path.dirname(source), target);
            if (path.basename(resolved) === "CHANGELOG.md") {
              node.url = `${REPO_BLOB}CHANGELOG.md${hash ? `#${hash}` : ""}`;
            } else if (resolved.startsWith(DOCS_ROOT + path.sep)) {
              const rel = path.relative(DOCS_ROOT, resolved);
              node.url = toRoute(rel, hash);
            }
          }
        }
      }
      for (const child of node.children ?? []) visit(child);
    };

    visit(tree);
  };
}

/**
 * Turns GitHub-style callouts (`> [!NOTE]`) into styled blockquotes.
 */
export function githubAlerts() {
  return (tree) => {
    const visit = (node) => {
      if (node.type === "blockquote" && node.children?.length) {
        const first = node.children[0];
        const paragraph = first?.children?.[0];
        if (first.type === "paragraph" && paragraph?.type === "text") {
          const match = paragraph.value.match(/^\[!([A-Z]+)\]\s*/);
          if (match && ALERT_KINDS.has(match[1])) {
            const kind = match[1].toLowerCase();
            paragraph.value = paragraph.value.slice(match[0].length);
            node.data = {
              hName: "blockquote",
              hProperties: { className: ["github-alert", `github-alert-${kind}`] },
            };
          }
        }
      }
      for (const child of node.children ?? []) visit(child);
    };

    visit(tree);
  };
}
