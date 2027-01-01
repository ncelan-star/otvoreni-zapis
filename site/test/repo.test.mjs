import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import {
  ROOT, parseTable, parseTags, parseReviews, cleanSpec, loadCatalog, parseInterventions, removedHashes, isoDate, formatSize,
} from '../src/lib/repo.mjs';

const read = (n) => readFileSync(path.join(ROOT, n), 'utf8');

test('tablica ARWEAVE.md: 5 zapisa s hashom i ID-em', () => {
  const t = parseTable(read('ARWEAVE.md'));
  assert.equal(t.length, 5);
  for (const e of t) {
    assert.match(e.sha256, /^[0-9a-f]{64}$/);
    assert.equal(e.id.length, 43);
    const actual = createHash('sha256').update(readFileSync(path.join(ROOT, e.name))).digest('hex');
    assert.equal(actual, e.sha256, e.name);
  }
  assert.equal(t.find((e) => e.name === 'slijepa-proba.pdf').size, 149894);
});

test('oznake iz ARWEAVE.md', () => {
  const tags = parseTags(read('ARWEAVE.md'));
  assert.match(tags['SHA-256'], /0712aaaa/);
});

test('recenzije: tri strojne, prva s metapodacima u zaglavlju', () => {
  const r = parseReviews(read('RECENZIJE.md'));
  assert.equal(r.length, 3);
  assert.deepEqual(r.map((x) => x.kind), ['strojna', 'strojna', 'strojna']);
  assert.equal(r[0].fields.Model, 'Muse Spark');
  assert.equal(r[0].date, '2026-12-27');
  assert.equal(r[1].fields.Model, 'Grok Bot');
  assert.equal(r[2].hash, '0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68');
});

test('prikaz specifikacije uklanja doslovne \\n i izvozni zapis bez izmjene izvornika', () => {
  const src = read('specifikacija-v01.md');
  const c = cleanSpec(src);
  assert.ok(c.literalNewlines > 0);
  assert.ok(c.removedExport);
  assert.ok(!c.text.includes('\\n'));
  assert.ok(!c.text.includes('page_last_edited_at'));
  assert.equal(read('specifikacija-v01.md'), src);
});

test('katalog: prvi zapis serije s brojem recenzija', () => {
  const { records } = loadCatalog();
  const r = records.find((x) => x.slug === 'slijepa-proba');
  assert.equal(r.serijaNaziv, 'Filozofija umjetne inteligencije');
  assert.ok(r.reviews.length >= 3);
  assert.deepEqual(r.reviewFiles, ['RECENZIJE.md', 'RECENZIJE-slijepa-proba.md']);
  assert.equal(r.orcid, '0009-0001-6517-5376');
});

test('datumi i veličine', () => {
  assert.equal(isoDate('27. prosinca 2026.'), '2026-12-27');
  assert.equal(formatSize(149894), '149.894 B');
});

test('evidencija intervencija: JSON blokovi u odjeljku Evidencija', () => {
  const t = '# X\n```json\n{"a":1}\n```\n## Evidencija\n```json\n{"vrsta":"izmjena_pravila"}\n```\n';
  assert.deepEqual(parseInterventions(t), [{ vrsta: 'izmjena_pravila' }]);
});

test('neispravan unos u evidenciji prekida čitanje', () => {
  assert.throws(() => parseInterventions('## Evidencija\n```json\n{\n```\n'));
});

test('uklanjanje, vraćanje i ponovno uklanjanje: vrijedi posljednji unos za hash', () => {
  const off = { vrsta: 'zakonsko_uklanjanje_iz_prikaza', zapis_sha256: 'a' };
  const on = { vrsta: 'vracanje_u_prikaz', zapis_sha256: 'a' };
  assert.deepEqual([...removedHashes([off])], ['a']);
  assert.deepEqual([...removedHashes([off, on])], []);
  assert.deepEqual([...removedHashes([off, on, off])], ['a']);
  assert.deepEqual([...removedHashes([off, { ...on, zapis_sha256: 'b' }])], ['a']);
});
