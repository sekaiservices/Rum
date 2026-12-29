# rum docs website

This is the Starlight (Astro) website for the rum documentation. It reads the
Markdown files from the repository's [`docs/`](../docs) folder, so the GitHub
docs and the website always show the same text.

## Run locally

```sh
cd website
npm install
npm run dev
```

## Build

```sh
cd website
npm run build
```

The static output is written to `website/dist`.

## Deploy on Vercel

Import the repository in Vercel. The root `vercel.json` sets the build command
and the output directory, so no dashboard settings are needed.

If you set a custom domain, you can set `site` in `website/astro.config.mjs`.
