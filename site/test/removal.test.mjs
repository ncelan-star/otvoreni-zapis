// Gradi stranicu iz privremene kopije zapisa i provjerava uklanjanje, vraćanje i nove recenzije.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { SITE_DIR, ROOT } from '../src/lib/repo.mjs';

const MD = '0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68';
const PDF = 'e399f3c6baa08432eb60bdc8ba68e0858001f7a8a0f7b1c7b33ecc648241f176';
const ASTRO = path.join(SITE_DIR, 'node_modules', 'astro', 'bin', 'astro.mjs');
const PHRASE = 'Zamjena je metodološka odluka';

function build(t, entries, review = '') {
  const root = mkdtempSync(path.join(tmpdir(), 'oz-root-'));
  const out = mkdtempSync(path.join(SITE_DIR, '.test-dist-'));
  t.after(() => { rmSync(root, { recursive: true, force: true }); rmSync(out, { recursive: true, force: true }); });
  for (const n of readdirSync(ROOT).filter((x) => /\.(md|pdf)$/.test(x))) copyFileSync(path.join(ROOT, n), path.join(root, n));
  const edit = (n, f) => writeFileSync(path.join(root, n), f(readFileSync(path.join(root, n), 'utf8')));
  edit('INTERVENCIJE.md', (s) => `${s.slice(0, s.search(/^## Evidencija/m))}## Evidencija\n${entries
    .map(([vrsta, hash], i) => `\n\`\`\`json\n${JSON.stringify({ id: i + 1, datum: '2027-01-15', vrsta, zapis_sha256: hash })}\n\`\`\`\n`).join('')}`);
  edit('RECENZIJE-slijepa-proba.md', (s) => s + review);
  const p = spawnSync(process.execPath, [ASTRO, 'build', '--outDir', out], {
    cwd: SITE_DIR, encoding: 'utf8', env: { ...process.env, OZ_ROOT: root, ASTRO_TELEMETRY_DISABLED: '1' },
  });
  assert.equal(p.status, 0, p.stdout + p.stderr);
  return { out, page: readFileSync(path.join(out, 'zapis', 'slijepa-proba', 'index.html'), 'utf8') };
}
const file = (out, n) => existsSync(path.join(out, 'datoteke', n));
const OFF = 'zakonsko_uklanjanje_iz_prikaza';
const ON = 'vracanje_u_prikaz';

for (const [label, hash] of [['Markdowna', MD], ['PDF-a', PDF]]) {
  test(`uklanjanje ${label} skriva tekst i obje datoteke`, (t) => {
    const { out, page } = build(t, [[OFF, hash]]);
    assert.ok(!page.includes(PHRASE));
    assert.ok(!page.includes('id="provjeri"'));
    assert.doesNotMatch(page, /href="[^"]*datoteke\/slijepa-proba/);
    assert.ok(!file(out, 'slijepa-proba.md'));
    assert.ok(!file(out, 'slijepa-proba.pdf'));
    assert.ok(file(out, 'INTERVENCIJE.md'));
  });
}

test('vraćanje u prikaz vraća tekst, datoteke i provjeru', (t) => {
  const { out, page } = build(t, [[OFF, MD], [ON, MD]]);
  assert.ok(page.includes(PHRASE));
  assert.ok(page.includes('id="provjeri"'));
  assert.ok(file(out, 'slijepa-proba.md'));
  assert.ok(file(out, 'slijepa-proba.pdf'));
});

test('recenzija iz nove datoteke prikazana je uz arhivirane', (t) => {
  const { out } = build(t, [], `\n## Recenzija 99 — Ime Prezime\n- **ORCID:** 0000-0002-1825-0097\n- **Datum:** 2027-01-05\n- **Hash zapisa (SHA-256):** \`${MD}\`\n\nTekst nove recenzije.\n`);
  const html = readFileSync(path.join(out, 'recenzije', 'index.html'), 'utf8');
  assert.match(html, /data-kind="ljudska"/);
  assert.ok(html.includes('Tekst nove recenzije.'));
  assert.ok(html.includes('Muse Spark'));
});
