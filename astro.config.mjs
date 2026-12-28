import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://refficiency.se',
  trailingSlash: 'always',
  integrations: [sitemap()],
});
