// Čitanje sadržaja iz korijena repozitorija pri buildu. Samo čitanje.
import { readFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
// Astro pri buildu premješta module u izlaznu mapu, pa astro.config.mjs zadaje stvarni korijen stranice.
export const SITE_DIR = process.env.OZ_SITE_DIR || path.resolve(HERE, '..', '..');
export const ROOT = process.env.OZ_ROOT ? path.resolve(process.env.OZ_ROOT) : path.resolve(SITE_DIR, '..');

export const GITHUB = 'https://github.com/ncelan-star/otvoreni-zapis';
export const blobUrl = (name) => `${GITHUB}/blob/main/${name}`;
export const arweaveUrl = (id) => `https://arweave.net/${id}`;
export const orcidUrl = (id) => `https://orcid.org/${id}`;

export function readBytes(name, root = ROOT) {
  return readFileSync(path.join(root, name));
}
export function readText(name, root = ROOT) {
  return readBytes(name, root).toString('utf8');
}
export function exists(name, root = ROOT) {
  return existsSync(path.join(root, name));
}
export function sha256(buf) {
  return createHash('sha256').update(buf).digest('hex');
}

const cells = (line) => line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
const unCode = (s) => s.replace(/^`|`$/g, '').trim();
const isSep = (line) => /^\s*\|[\s:\-|]+\|\s*$/.test(line);

export function parseSize(text) {
  const m = /(\d{1,3}(?:\.\d{3})+|\d+)\s?B\b/.exec(text || '');
  return m ? Number(m[1].replace(/\./g, '')) : null;
}
export function formatSize(n) {
  return n == null ? '—' : `${String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.')} B`;
}

// Tablica zapisa iz ARWEAVE.md (stupci prema zaglavlju)
export function parseTable(text) {
  const lines = text.split('\n');
  const out = [];
  for (let i = 0; i < lines.length - 1; i++) {
    if (!lines[i].trim().startsWith('|') || !isSep(lines[i + 1])) continue;
    const h = cells(lines[i]).map((x) => x.toLowerCase());
    const col = {};
    h.forEach((x, idx) => {
      if (col.name == null && (x.includes('dokument') || x.includes('datoteka'))) col.name = idx;
      else if (col.size == null && x.includes('veličina')) col.size = idx;
      else if (col.sha == null && x.includes('sha-256')) col.sha = idx;
      else if (col.id == null && x.includes('transaction')) col.id = idx;
    });
    if (col.name == null || col.sha == null) continue;
    for (let j = i + 2; j < lines.length && lines[j].trim().startsWith('|'); j++) {
      const c = cells(lines[j]);
      out.push({
        name: unCode(c[col.name] || ''),
        size: parseSize(c[col.size]),
        sha256: unCode(c[col.sha] || '').toLowerCase(),
        id: unCode(c[col.id] || ''),
      });
    }
    break;
  }
  return out;
}

export function parseTags(text) {
  const tags = {};
  let inTags = false;
  for (const line of text.split('\n')) {
    if (line.startsWith('#')) { inTags = /oznake|tags/i.test(line); continue; }
    if (!inTags) continue;
    const m = /^\s*-\s*`?([A-Za-z0-9-]+)`?\s*:\s*(.*)$/.exec(line);
    if (m) tags[m[1]] = m[2].trim();
  }
  return tags;
}

const HR_MONTHS = ['siječnja', 'veljače', 'ožujka', 'travnja', 'svibnja', 'lipnja', 'srpnja', 'kolovoza',
  'rujna', 'listopada', 'studenoga', 'prosinca'];
export function isoDate(text) {
  const t = (text || '').trim().replace(/\.$/, '');
  if (/^\d{4}-\d{2}-\d{2}$/.test(t)) return t;
  const m = /^(\d{1,2})\.\s*(\S+)\s+(\d{4})$/.exec(t);
  if (m && HR_MONTHS.includes(m[2])) {
    return `${m[3]}-${String(HR_MONTHS.indexOf(m[2]) + 1).padStart(2, '0')}-${m[1].padStart(2, '0')}`;
  }
  return null;
}
export function hrDate(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
  if (!m) return iso || '—';
  return `${Number(m[3])}. ${HR_MONTHS[Number(m[2]) - 1]} ${m[1]}.`;
}

// Recenzije: prva s metapodacima u zaglavlju, ostale s popisom polja
export function parseReviews(text) {
  const reviews = [];
  let cur = null;
  let body = [];
  const flush = () => { if (cur) cur.body = body.join('\n').trim(); };
  for (const line of text.split('\n')) {
    const h = /^## Recenzija (\d+)\s+—\s+(.+?)\s*$/.exec(line);
    if (h) {
      flush();
      cur = { number: Number(h[1]), name: h[2], fields: {}, body: '' };
      body = [];
      const f = /^(.+?)\s+\(operator:\s*([^,]+),\s*model\s+([^,]+),\s*([^)]+)\)$/.exec(h[2]);
      if (f) {
        cur.name = f[1];
        cur.fields = { Operator: f[2].trim(), Model: f[3].trim(), Datum: f[4].trim() };
      }
      reviews.push(cur);
      continue;
    }
    if (!cur) continue;
    const fm = /^-\s+\*\*([^*:]+?):?\*\*:?\s*(.+?)\s*$/.exec(line);
    if (fm && !body.some((l) => l.trim())) {
      cur.fields[fm[1].trim()] = fm[2].trim().replace(/^`|`$/g, '');
      continue;
    }
    body.push(line);
  }
  flush();
  for (const r of reviews) {
    r.kind = r.fields.ORCID ? 'ljudska' : (r.fields.Model && r.fields.Operator && r.fields.Datum ? 'strojna' : 'nepoznato');
    r.date = isoDate(r.fields.Datum);
    r.hash = r.fields['Hash zapisa (SHA-256)'] || null;
  }
  return reviews;
}

export function reviewRecordHash(text) {
  const m = /SHA-256\s*\(\s*([\w.\-/]+)\s*\)\s*:\s*`?([0-9a-f]{64})/.exec(text);
  return m ? { file: m[1], sha256: m[2] } : null;
}

// Prikaz specifikacije: doslovni \n u retke, završni izvozni zapis izostavljen. Izvornik se ne mijenja.
export function cleanSpec(text) {
  let t = text;
  const cut = t.indexOf('</content>');
  let removedExport = false;
  if (cut !== -1) { t = t.slice(0, cut); removedExport = true; }
  const literal = (t.match(/\\n/g) || []).length;
  t = t.replace(/\\n/g, '\n');
  return { text: t.trimEnd() + '\n', literalNewlines: literal, removedExport };
}

export function stripH1(md) {
  const lines = md.split('\n');
  const i = lines.findIndex((l) => l.startsWith('# '));
  const title = i >= 0 ? lines[i].slice(2).trim() : null;
  if (i >= 0) lines.splice(i, 1);
  return { title, body: lines.join('\n') };
}

// Evidencija intervencija: JSON blokovi u odjeljku „Evidencija”
export function parseInterventions(text) {
  const out = [];
  const idx = text.search(/^## Evidencija/m);
  if (idx === -1) return out;
  const re = /```json\n([\s\S]*?)```/g;
  let m;
  // Neispravan unos prekida build: inače bi uklonjeni zapis mogao ostati u prikazu.
  while ((m = re.exec(text.slice(idx)))) out.push(JSON.parse(m[1]));
  return out;
}

// Hashovi trenutačno uklonjeni iz prikaza: za svaki hash vrijedi posljednje uklanjanje ili vraćanje.
export function removedHashes(interventions) {
  const removed = new Set();
  for (const x of interventions) {
    if (x.vrsta === 'zakonsko_uklanjanje_iz_prikaza') removed.add(x.zapis_sha256);
    else if (x.vrsta === 'vracanje_u_prikaz') removed.delete(x.zapis_sha256);
  }
  return removed;
}

export function loadCatalog(root = ROOT, config) {
  const cfg = config || JSON.parse(readFileSync(path.join(SITE_DIR, 'src', 'zapisi.json'), 'utf8'));
  const arweaveText = readText('ARWEAVE.md', root);
  const table = parseTable(arweaveText);
  const byName = Object.fromEntries(table.map((e) => [e.name, e]));
  const interventions = exists('INTERVENCIJE.md', root) ? parseInterventions(readText('INTERVENCIJE.md', root)) : [];
  const hashes = removedHashes(interventions);
  const fileRemoved = (name) => hashes.size > 0 && exists(name, root) && hashes.has(sha256(readBytes(name, root)));
  const removedFiles = new Set();
  const records = cfg.zapisi.map((z) => {
    const md = byName[z.markdown] || null;
    const pdf = byName[z.pdf] || null;
    // Markdown i PDF isti su tekst: uklanjanje jednoga skriva oba.
    const removed = fileRemoved(z.markdown) || fileRemoved(z.pdf);
    if (removed) { removedFiles.add(z.markdown); removedFiles.add(z.pdf); }
    const reviewFiles = [z.recenzije || []].flat();
    for (const n of reviewFiles) if (fileRemoved(n)) removedFiles.add(n);
    const reviews = reviewFiles.filter((n) => !removedFiles.has(n))
      .flatMap((n) => parseReviews(readText(n, root)).map((rv) => ({ ...rv, file: n })));
    const h1 = exists(z.markdown, root) ? stripH1(readText(z.markdown, root)).title : null;
    return {
      ...z,
      serijaNaziv: cfg.serije[z.serija]?.naziv || z.serija,
      mdEntry: md, pdfEntry: pdf, reviews, h1,
      removed, reviewFiles,
      popratni: (z.popratni || []).map((n) => byName[n]).filter(Boolean),
    };
  });
  for (const e of table) if (fileRemoved(e.name)) removedFiles.add(e.name);
  const downloads = new Set([...table.map((e) => e.name), ...records.flatMap((r) => r.reviewFiles),
    'INTERVENCIJE.md', 'VERZIJE.md']);
  const files = [...downloads].filter((n) => exists(n, root) && !removedFiles.has(n));
  return { cfg, table, tags: parseTags(arweaveText), records, interventions, removedFiles, files };
}
