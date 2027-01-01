// Izvorne datoteke iz korijena repozitorija, bajt po bajt, za preuzimanje i provjeru u pregledniku.
import type { APIRoute } from 'astro';
import { loadCatalog, readBytes } from '../../lib/repo.mjs';

export function getStaticPaths() {
  // Datoteke uklonjene iz lokalnog prikaza ne ulaze u build.
  return loadCatalog().files.map((name) => ({ params: { name } }));
}

export const GET: APIRoute = ({ params }) => {
  const buf = readBytes(params.name as string);
  return new Response(new Uint8Array(buf));
};
