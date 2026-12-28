import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// The folder the site lives in: https://refficiency.se/zibaldone/
export const base = '/zibaldone';

export default defineConfig({
  site: 'https://refficiency.se',
  base,
  outDir: `./dist${base}`,
  trailingSlash: 'always',
  integrations: [sitemap()],
});
