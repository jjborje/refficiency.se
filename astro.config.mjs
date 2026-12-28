import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://refficiency.se',
  trailingSlash: 'always',
  integrations: [sitemap()],
  // The first address of the bidding-zone insight
  redirects: { '/insights/elomraden-2026': '/insights/sweden-bidding-zones-2026/' },
});
