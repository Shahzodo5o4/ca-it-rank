// Yillik IT nashrlar va iqtiboslar — faqat tekshiruvdan o'tgan qiymatlar.
// Manba: scripts/export_research_by_year.py (linked_works + OpenAlex keshi).
// pubs_verified: yillar yig'indisi == PALL; cits_verified: yillar yig'indisi C dan ko'pi bilan max(2, 0.5%) farq qiladi (cits_diff).
import raw from './research_by_year.json';
import logoManifest from './logo_manifest.json';

export interface YearRow {
  year: number;
  publications: number | null;
  citations: number | null;
}

type Entry = { pubs: Record<string, number> | null; pubs_verified: boolean; cits: Record<string, number> | null; cits_verified: boolean; cits_diff?: number | null };
const DATA = raw as Record<string, Entry>;

export const YEARS = [2021, 2022, 2023, 2024, 2025];

/** Tekshiruvdan o'tgan yillik qatorlar. Hech biri tekshirilmagan bo'lsa — bo'sh massiv. */
export function researchByYear(rorId: string): { rows: YearRow[]; pubsVerified: boolean; citsVerified: boolean; citsDiff: number } {
  const e = DATA[rorId];
  const pubsVerified = !!(e && e.pubs_verified && e.pubs);
  const citsVerified = !!(e && e.cits_verified && e.cits);
  const citsDiff = citsVerified ? e!.cits_diff || 0 : 0;
  if (!pubsVerified && !citsVerified) return { rows: [], pubsVerified, citsVerified, citsDiff };
  const rows = YEARS.map((y) => ({
    year: y,
    publications: pubsVerified ? e!.pubs![String(y)] ?? 0 : null,
    citations: citsVerified ? e!.cits![String(y)] ?? 0 : null,
  }));
  return { rows, pubsVerified, citsVerified, citsDiff };
}

const LOGOS = logoManifest as Record<string, string>;

/** Lokal saqlangan logo (public/logos). Yo'q bo'lsa — null. */
export function localLogo(rorId: string): string | null {
  return LOGOS[rorId] ? `${import.meta.env.BASE_URL}${LOGOS[rorId]}` : null;
}
