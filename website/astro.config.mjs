// @ts-check
import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";
import { rewriteLinks, githubAlerts } from "./src/remark-docs.mjs";

export default defineConfig({
  // The images in the docs are already small SVG/PNG files. Skip sharp image
  // processing so the build has no native dependency.
  image: {
    service: { entrypoint: "astro/assets/services/noop" },
  },
  integrations: [
    starlight({
      title: "rum",
      description:
        "rum is an async Python API wrapper for the Discord API, forked from Pycord.",
      logo: {
        src: "./src/assets/logo.svg",
      },
      social: [
        {
          icon: "github",
          label: "GitHub",
          href: "https://github.com/breedservices/Rum",
        },
      ],
      editLink: {
        baseUrl: "https://github.com/breedservices/Rum/edit/master/docs/",
      },
      // The docs live in the repository's `docs/` folder and are loaded from
      // there by the content collection. Tell Starlight to process them too.
      markdown: {
        processedDirs: ["./.generated/docs"],
      },
      customCss: ["./src/styles/custom.css"],
      sidebar: [
        {
          label: "Guides",
          items: [
            { label: "Introduction", link: "/" },
            { slug: "installing" },
            { slug: "quickstart" },
            { slug: "intents" },
            { slug: "cogs" },
            { slug: "logging" },
            { slug: "faq" },
            { slug: "discord" },
          ],
        },
        {
          label: "Extensions",
          autogenerate: { directory: "ext" },
        },
        {
          label: "API Reference",
          collapsed: true,
          autogenerate: { directory: "api", collapsed: true },
        },
        {
          label: "Project",
          items: [
            { slug: "version_guarantees" },
            { slug: "migrating_to_v1" },
            { slug: "migrating_to_v2" },
            { slug: "old_changelog" },
          ],
        },
      ],
    }),
  ],
  markdown: {
    remarkPlugins: [rewriteLinks, githubAlerts],
  },
});
