# Agent instructions

## Documentation rule

Every update must be documented in the text docs and on the docs website.

The website (`website/`) reads the same Markdown files from `docs/` that GitHub
renders. You update the text docs once and the website updates from them. Do
not add content only to the website, and do not add content only to
`CHANGELOG.md`.

For every code or behavior change:

1. Update the matching page in `docs/`. Examples:
   - new guide or feature page: `docs/<name>.mdx`
   - extension page: `docs/ext/<name>/index.mdx`
   - API text: the page under `docs/api/`
2. Add an entry under `## [Unreleased]` in `CHANGELOG.md`.
3. If a docstring changed, or a module was added or removed, regenerate the
   API reference:
   ```sh
   uv run --with pypandoc-binary python docs/generate_reference.py
   ```
4. If you add or rename a top-level guide or extension, update the sidebar in
   `website/astro.config.mjs`.
5. Check that the website still builds:
   ```sh
   cd website && npm run build
   ```
6. Keep `README.md` and the docs text in sync when install steps, commands, or
   feature lists change.

Treat a missing docs update as an unfinished change.

## Commit and GitHub attribution

Do not add yourself as a co-author on commits or on GitHub. Do not add a
`Co-Authored-By` line, a `Generated with ...` footer, or any other AI
attribution to commit messages, pull requests, issues, or comments. Commit as
the repository author only.
