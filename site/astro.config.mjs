import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

const repo = 'stagehand';
const site = 'https://dass-blood.github.io';
const base = `/${repo}/`;
const group = (label, ...pages) => ({ label, items: pages.map((slug) => ({ slug })) });
const card = `${site}${base}social-preview.png`;

export default defineConfig({
  site,
  base,
  trailingSlash: 'always',
  publicDir: '../assets',
  integrations: [
    starlight({
      title: repo,
      favicon: '/icon.png',
      head: [
        { tag: 'meta', attrs: { property: 'og:image', content: card } },
        { tag: 'meta', attrs: { property: 'og:image:width', content: '1280' } },
        { tag: 'meta', attrs: { property: 'og:image:height', content: '640' } },
        { tag: 'meta', attrs: { property: 'og:image:alt', content: 'stagehand: replay UI tests without windows' } },
        { tag: 'meta', attrs: { name: 'twitter:image', content: card } },
      ],
      components: {
        Header: './src/components/Header.astro',
        ThemeProvider: './src/components/Theme.astro',
        Hero: './src/components/Hero.astro',
        Footer: './src/components/Footer.astro',
      },
      customCss: ['./src/theme.css'],
      expressiveCode: { styleOverrides: { borderRadius: '8px', codeFontSize: '0.875rem' } },
      social: [{ icon: 'github', label: 'GitHub', href: `https://github.com/dass-blood/${repo}` }],
      sidebar: [
        group('Get started', 'overview', 'installation', 'quickstart'),
        group('Concepts', 'concepts/headless', 'concepts/selectors', 'concepts/time'),
        group('Guides', 'guides/instrument', 'guides/ci', 'guides/client', 'guides/troubleshooting'),
        group('Reference', 'reference/cli', 'reference/library', 'reference/protocol', 'reference/scenarios'),
        group('Compatibility', 'compatibility/platforms', 'compatibility/blood', 'compatibility/limits'),
        group(
          'Development',
          'development/architecture',
          'development/tests',
          'development/contributing',
          'development/security',
        ),
      ],
    }),
  ],
});
