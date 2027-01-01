// Provjera gotovog builda (pokreće se nakon `npm run build`; bez builda se preskače).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { SITE_DIR, ROOT, parseTable } from '../src/lib/repo.mjs';

const DIST = path.join(SITE_DIR, 'dist');
const built = existsSync(path.join(DIST, 'index.html'));

function walk(dir) {
  return readdirSync(dir).flatMap((n) => {
    const p = path.join(dir, n);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });
}

test('datoteke u buildu identične su izvornima bajt po bajt', { skip: !built }, () => {
  for (const e of parseTable(readFileSync(path.join(ROOT, 'ARWEAVE.md'), 'utf8'))) {
    const p = path.join(DIST, 'datoteke', e.name);
    assert.ok(existsSync(p), e.name);
    assert.equal(createHash('sha256').update(readFileSync(p)).digest('hex'), e.sha256, e.name);
  }
});

test('HTML bez vanjskih skripti, fontova i trackera', { skip: !built }, () => {
  for (const f of walk(DIST).filter((p) => p.endsWith('.html'))) {
    const html = readFileSync(f, 'utf8');
    assert.doesNotMatch(html, /<script[^>]+src=["']https?:/i, f);
    assert.doesNotMatch(html, /<link[^>]+href=["']https?:/i, f);
    assert.doesNotMatch(html, /fonts\.(googleapis|gstatic)|googletagmanager|google-analytics|plausible|matomo|@font-face/i, f);
  }
});

test('stranica zapisa sadrži ORCID, Substack, 5 Arweave poveznica i provjeru', { skip: !built }, () => {
  const html = readFileSync(path.join(DIST, 'zapis', 'slijepa-proba', 'index.html'), 'utf8');
  assert.match(html, /0009-0001-6517-5376/);
  assert.match(html, /nikolacelan\.substack\.com\/p\/slijepa-proba-turing-wittgenstein/);
  const ids = new Set([...html.matchAll(/https:\/\/arweave\.net\/([A-Za-z0-9_-]{43})/g)].map((m) => m[1]));
  assert.equal(ids.size, 5);
  assert.match(html, /crypto\.subtle\.digest/);
  assert.match(html, /data-expected="0712aaaa/);
  assert.match(html, /data-expected="e399f3c6/);
});
