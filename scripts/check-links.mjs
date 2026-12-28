// Run after "npm run build": stops with an error if a page links to something that isn't in dist/
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';

const dist = 'dist';
const missing = [];
const pages = readdirSync(dist, { recursive: true }).map((f) => f.replaceAll('\\', '/')).filter((f) => f.endsWith('.html'));
for (const page of pages) {
  // Leave out scripts, where addresses can be put together while the page runs
  const html = readFileSync(join(dist, page), 'utf8').replace(/<script\b[^>]*>[\s\S]*?<\/script>/g, (s) => s.slice(0, s.indexOf('>') + 1));
  for (const [, raw] of html.matchAll(/\s(?:href|src)="([^"]*)"/g)) {
    const url = raw.replace(/[?#].*$/, '');
    if (!url || /^([a-z][a-z0-9+.-]*:|\/\/)/i.test(url)) continue;
    const path = decodeURIComponent(url);
    const target = join(dist, path.startsWith('/') ? path : join(dirname(page), path));
    if (!existsSync(path.endsWith('/') ? join(target, 'index.html') : target)) missing.push(`${page}: ${raw}`);
  }
}
if (missing.length) {
  console.error(`Broken links:\n${missing.join('\n')}`);
  process.exit(1);
}
console.log(`${pages.length} pages, no broken links`);
