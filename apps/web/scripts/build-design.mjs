// Gera /design/exemplo/gerado a partir das fontes do app e confere a paleta.
import { build } from 'esbuild';
import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const web = join(dirname(fileURLToPath(import.meta.url)), '..');
const out = join(web, '../../design/exemplo/gerado');
const notice = '/* Arquivo gerado por `npm run design:build` em apps/web. Não edite. */\n';

const theme = await readFile(join(web, 'src/styles/tokens.css'), 'utf8');
const colors = new Map(
  [...theme.matchAll(/--color-([a-z]+-\d+): (#[0-9a-f]{6});/g)].map(([, name, hex]) => [name, hex]),
);
colors.set('white', '#ffffff');

const chart = await readFile(join(web, 'src/app/shared/ui/echarts-panel/chart-theme.ts'), 'utf8');
for (const [hex] of chart.matchAll(/#[0-9a-f]{6}/g)) {
  if (![...colors.values()].includes(hex)) {
    throw new Error(`chart-theme.ts usa ${hex}, que não existe em tokens.css`);
  }
}

// Pares documentados em /design/cores.md: [texto ou limite, fundo, contraste mínimo].
const pairs = [
  ['slate-950', 'white', 4.5],
  ['slate-700', 'slate-100', 4.5],
  ['slate-600', 'slate-50', 4.5],
  ['slate-500', 'slate-50', 4.5],
  ['slate-400', 'white', 4.5],
  ['slate-300', 'white', 3],
  ['brand-700', 'brand-50', 4.5],
  ['white', 'brand-600', 4.5],
  ['slate-200', 'cockpit-950', 4.5],
  ['amber-900', 'amber-50', 4.5],
  ['slate-950', 'amber-300', 4.5],
  ['emerald-800', 'emerald-50', 4.5],
  ['sky-800', 'sky-50', 4.5],
  ['rose-800', 'rose-50', 4.5],
  ['amber-500', 'slate-50', 3],
  ['amber-500', 'cockpit-950', 3],
  ['emerald-500', 'white', 3],
  ['sky-400', 'white', 3],
  ['rose-600', 'white', 3],
];
const luminance = (hex) => {
  const [r, g, b] = [1, 3, 5]
    .map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
for (const [front, back, minimum] of pairs) {
  const [low, high] = [luminance(colors.get(front)), luminance(colors.get(back))].sort((a, b) => a - b);
  const ratio = (high + 0.05) / (low + 0.05);
  console.log(`${front} / ${back}: ${ratio.toFixed(2)} (mínimo ${minimum})`);
  if (ratio < minimum) {
    throw new Error(`Contraste insuficiente: ${front} sobre ${back}`);
  }
}

await mkdir(out, { recursive: true });
await writeFile(join(out, 'tokens.css'), notice + theme.replace('@theme static', ':root'));
await writeFile(
  join(out, 'elementos-3d.css'),
  notice + (await readFile(join(web, 'src/styles/elementos-3d.css'), 'utf8')),
);
for (const family of ['public-sans', 'source-serif-4', 'roboto-mono']) {
  const file = `${family}-latin-wght-normal.woff2`;
  await copyFile(
    join(web, 'node_modules/@fontsource-variable', family, 'files', file),
    join(out, file),
  );
}
await copyFile(
  join(web, 'public/assets/hazard-icon-institucional.svg'),
  join(out, 'hazard-icon-institucional.svg'),
);
// Script clássico, e não módulo, para o exemplo abrir direto do disco (file://).
await build({
  entryPoints: [join(web, 'src/app/shared/ui/aircraft-plate/aircraft-scene.ts')],
  outfile: join(out, 'hazard-3d.js'),
  bundle: true,
  minify: true,
  format: 'iife',
  globalName: 'Hazard3D',
  target: 'es2022',
  logLevel: 'warning',
});
