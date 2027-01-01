// Izvorne datoteke iz korijena repozitorija, bajt po bajt, za preuzimanje i provjeru u pregledniku.
import type { APIRoute } from 'astro';
import { loadCatalog, readBytes, exists } from '../../lib/repo.mjs';

export function getStaticPaths() {
  const { table } = loadCatalog();
  const names = new Set(table.map((e) => e.name));
  for (const extra of ['INTERVENCIJE.md', 'VERZIJE.md']) if (exists(extra)) names.add(extra);
  return [...names].map((name) => ({ params: { name } }));
}

export const GET: APIRoute = ({ params }) => {
  const buf = readBytes(params.name as string);
  return new Response(new Uint8Array(buf));
};
