# Zibaldone

The site at https://refficiency.se/zibaldone/, built with [Astro](https://astro.build). Every push to `main` publishes it.

The folder name is set in `astro.config.mjs`. The page at https://refficiency.se/ is `root/index.html`. `scripts/root.mjs` publishes it, and forwards the page addresses from before the move to `/zibaldone`.

## Write a blog post

In the browser, with nothing installed:

1. On GitHub, open the folder `src/content/blog` and choose Add file, Create new file.
2. Name it, for example, `my-post.md`. The name becomes the address: `/zibaldone/blog/my-post/`.
3. Paste this at the top, fill it in, and write the text below it in Markdown:

   ```
   ---
   title: "Post title"
   summary: "One or two sentences for the list."
   date: 2027-01-15
   lang: en
   draft: false
   ---
   ```

   Use `lang: sv` for a post in Swedish, and `draft: true` for one that is not ready.
4. Choose Commit changes. The post is live a minute or two later.

If something is wrong in the file, the site stays as it was and the Actions tab on GitHub shows the error.

## Change something

Open the file on GitHub, click the pencil, edit and commit. To undo a change, open the commit and choose Revert.

| What | File |
| --- | --- |
| Name, email, intro, headings, menu | `src/site.ts` |
| About page | `src/pages/about.astro` |
| Front page of refficiency.se | `root/index.html` |
| An insight | `src/content/insights/<id>/index.md` |
| Blog posts | `src/content/blog/` |
| Colours and type | `src/styles/global.css` |

## Insights

Each insight has one id, used everywhere. It is also the address: `/zibaldone/insights/<id>/`. Everything about an insight is in these places, and nothing has to be registered anywhere else:

| Where | What |
| --- | --- |
| `src/content/insights/<id>/index.md` | Title, summary, date and text. Required. Same top section as a blog post |
| `src/content/insights/<id>/thumbnail.svg` | The small picture in the list, 168 × 96. Optional |
| `public/pieces/<id>/index.html` | An interactive page with its own design, shown in a frame above the text. Optional |
| `src/content/insights/<id>/dashboard.html` | A Claude dashboard, shown above the text. Optional |
| `public/data/<id>/` | Files to download. A dashboard gets every `.json` here as a dataset, named after the file |

- **Frame height:** copy the last `<script>` in `public/pieces/e-ledger-explainer/index.html` into a new interactive page, so the frame grows to fit.
- **Own title:** set `ownTitle: true` in `index.md` if the interactive part shows its own title.
- **Sources and method** go in the text of the insight.
- **Links** that start with `/`, such as `/data/<id>/x.csv`, get `/zibaldone` in front when the site is built. That goes for links in Markdown and HTML, not for addresses inside a script: write those relative to the page (`../../data/<id>/x.json`).
- **Everything here is public,** including drafts, branches and pull requests. Files in `public/` are published as they are.
- **GitHub's limits:** 1 GB for the whole site, 100 MB per file, 25 MB per file when uploading in the browser.

## Pull requests

A change can be made on a branch and reviewed in a pull request before it goes live. The Check workflow builds the site and looks for broken links. Merging to `main` publishes it.

## Run it on your computer

Needs Node 22 or later.

```
npm install
npm run dev
```

Then open http://localhost:4321/zibaldone/. Drafts show here but are never published.

To check a change as GitHub does: `npm run build`, then `npm run check`.

## Hosting

GitHub Pages publishes the site through `.github/workflows/deploy.yml`. In the repository's Settings, Pages, Source is GitHub Actions and the custom domain is `refficiency.se`. The domain is at Loopia, with these records:

| Subdomain | Type | Value |
| --- | --- | --- |
| @ | A | 185.199.108.153 |
| @ | A | 185.199.109.153 |
| @ | A | 185.199.110.153 |
| @ | A | 185.199.111.153 |
| www | CNAME | jjborje.github.io |

Leave the MX and TXT records at Loopia alone: they are for email.
