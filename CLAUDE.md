# Zibaldone

Static Astro site. A push to `main` publishes it at https://refficiency.se/zibaldone/. README.md explains the structure: read "Insights" before you add or change one.

- Work on a branch and open a pull request. Never push to `main`.
- Before you open it: `npm ci`, `npm run build`, `npm run check`. Then look at the changed page in a browser, in light and dark mode and at phone width.
- Work on one insight or post stays in that insight's or post's own files. Changes to shared files (`src/site.ts`, `src/components`, `src/layouts`, `src/pages`, `src/styles`, `public/js`, `scripts`, `root`, `.github`, config) go in a separate pull request.
- An insight's id is its address. Never rename it without a forward in `scripts/root.mjs`.
- When an insight's figures change, update its summary, `updated` date, thumbnail and downloads together, so that they match.
- All text on the site is in English.
- This repository is public, and so are its branches, pull requests and commit messages.
