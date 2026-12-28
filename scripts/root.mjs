// Runs after "astro build". The site itself is in dist/zibaldone; this adds what lies outside it.
import { copyFileSync, cpSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import config, { base } from '../astro.config.mjs';

const dist = 'dist';
const home = join(dist, base);

// Links that start with "/" in Markdown and in public/*.html: put the folder in front
const links = new RegExp(`((?:href|src)=")/(?!/|${base.slice(1)}/)`, 'g');
for (const file of readdirSync(home, { recursive: true }).filter((f) => f.endsWith('.html'))) {
  const before = readFileSync(join(home, file), 'utf8');
  const after = before.replace(links, `$1${base}/`);
  if (after !== before) writeFileSync(join(home, file), after);
}

// The page at https://refficiency.se/
cpSync('root', dist, { recursive: true });

// GitHub Pages and search engines look for these at the top level only
renameSync(join(home, 'robots.txt'), join(dist, 'robots.txt'));
copyFileSync(join(home, '404.html'), join(dist, '404.html'));
// Feed readers that follow the first address
copyFileSync(join(home, 'rss.xml'), join(dist, 'rss.xml'));

// The addresses from before the move to /zibaldone (December 2026)
const moved = {
  '/about/': '/about/',
  '/blog/': '/blog/',
  '/blog/zibaldone/': '/blog/zibaldone/',
  '/insights/': '/insights/',
  '/insights/biogenic-co2-eea/': '/insights/biogenic-co2-eea/',
  '/insights/e-ledger-explainer/': '/insights/e-ledger-explainer/',
  '/insights/sweden-bidding-zones-2026/': '/insights/sweden-bidding-zones-2026/',
  '/insights/elomraden-2026/': '/insights/sweden-bidding-zones-2026/',
};
for (const [from, to] of Object.entries(moved)) {
  const url = config.site + base + to;
  mkdirSync(join(dist, from), { recursive: true });
  writeFileSync(join(dist, from, 'index.html'), `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Zibaldone</title>
<link rel="canonical" href="${url}"><meta http-equiv="refresh" content="0;url=${base + to}"></head>
<body><p>This page has moved to <a href="${base + to}">${url}</a></p></body></html>
`);
}
