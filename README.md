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
| Text around an insight | `src/content/insights/` |
| Blog posts | `src/content/blog/` |
| Colours and type | `src/styles/global.css` |

## Add an insight

Same as a post, but in `src/content/insights/`. To show something interactive made in Claude:

- **A self-contained HTML page:** put it in `public/pieces/<id>/index.html`, add `<id>` to the list in `src/content.config.ts` and to `frames` in `src/components/Piece.astro`, then set `piece: <id>` in the Markdown file. Copy the last `<script>` in `public/pieces/e-ledger/index.html` so the frame grows to fit.
- **A Claude dashboard:** see `biogenic-co2` in `src/components/Piece.astro`. The page goes in `src/pieces/`, its data in `public/data/`.

Files in `public/` are published as they are, so visitors can download them. Links that start with `/`, such as `/data/x.csv`, get `/zibaldone` in front when the site is built. That goes for links in Markdown and HTML, not for addresses inside a script: write those relative to the page (`../../data/x.json`). GitHub's limits: 1 GB for the whole site, 100 MB per file, 25 MB per file when uploading in the browser.

## Run it on your computer

Needs Node 22 or later.

```
npm install
npm run dev
```

Then open http://localhost:4321/zibaldone/. Drafts show here but are never published.

## Put it online

1. Create an empty **public** repository on GitHub, for example `refficiency.se`, and push this folder to it on the branch `main`.
2. In the repository: Settings, Pages. Set Source to **GitHub Actions**.
3. On the same page, enter `refficiency.se` under Custom domain and save. Do this before changing DNS, so that nobody else can claim the domain on GitHub.
4. In Loopia Kundzon, open refficiency.se and its DNS editor. Leave MX and TXT records alone: they are for email.

   | Subdomain | Type | Value |
   | --- | --- | --- |
   | @ | A | 185.199.108.153 |
   | @ | A | 185.199.109.153 |
   | @ | A | 185.199.110.153 |
   | @ | A | 185.199.111.153 |
   | www | CNAME | jjborje.github.io |

   Remove the A records that point at Loopia's parking page, on both @ and www.
5. When GitHub has checked the domain (up to 24 hours), tick **Enforce HTTPS**.

## Data sources

- Biogenic CO₂: EEA Industrial Reporting v16, doi:10.2909/657ac3cb-affa-4295-a4a9-27b4f539adab
- Sweden’s bidding zones SE1–SE4: ENTSO-E Transparency Platform (prices, load, generation, physical flows), JAO Nordic publication tool (SDAC flows), the Riksbank (EUR/SEK), Swedish Energy Markets Inspectorate PM2026:01 (who receives congestion income)
