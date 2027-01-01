import { readdirSync, statSync } from 'node:fs';
import { defineConfig } from 'vite';

/** `import sizes from 'virtual:sizes'`: bytes of every file under public, for the bar while the page loads. */
const sizes = () => ({
  name: 'sizes',
  resolveId: (id) => (id === 'virtual:sizes' ? '\0sizes' : null),
  load: (id) => {
    if (id !== '\0sizes') return null;
    const all = readdirSync('public', { recursive: true }).map((f) => [String(f).replaceAll('\\', '/'), statSync(`public/${f}`)]).filter(([, s]) => s.isFile());
    return `export default ${JSON.stringify(Object.fromEntries(all.sort(([a], [b]) => (a < b ? -1 : 1)).map(([f, s]) => [f, s.size])))};`;
  },
});

export default defineConfig({ base: './', plugins: [sizes()], build: { outDir: 'dist', chunkSizeWarningLimit: 2000 } });
