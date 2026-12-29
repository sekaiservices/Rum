import { defineCollection } from "astro:content";
import { docsSchema } from "@astrojs/starlight/schema";
import { glob } from "astro/loaders";

// The site reads the repository's own `docs/` folder. One folder, two
// renderers: GitHub shows the raw Markdown, this site shows the HTML.
export const collections = {
  docs: defineCollection({
    loader: glob({
      base: "./.generated/docs",
      pattern: ["**/[^_]*.{md,mdx}", "!**/_*/**"],
      generateId: ({ entry }) =>
        entry.replace(/\.(md|mdx)$/i, "").toLowerCase(),
    }),
    schema: docsSchema(),
  }),
};
