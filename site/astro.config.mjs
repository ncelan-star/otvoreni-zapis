import { fileURLToPath } from 'node:url';
import { defineConfig } from 'astro/config';

process.env.OZ_SITE_DIR = fileURLToPath(new URL('.', import.meta.url));

// SITE i BASE postavljaju se pri buildu za odredište:
//   zapis.nikolacelan.hr / Cloudflare Pages: SITE=https://zapis.nikolacelan.hr BASE=/
//   GitHub Pages (projekt): SITE=https://ncelan-star.github.io BASE=/otvoreni-zapis/
export default defineConfig({
  site: process.env.SITE || 'https://zapis.nikolacelan.hr',
  base: process.env.BASE || '/',
  output: 'static',
  trailingSlash: 'ignore',
  build: { format: 'directory', inlineStylesheets: 'always' },
  devToolbar: { enabled: false },
  telemetry: false,
});
