// Universitetlarning aniq manzillari (rasmiy saytlardan, 2026-09-17 da tekshirilgan).
// Koordinata faqat manbada bo'lsa olinadi; bo'lmasa shahar markazi (taxminiy) ishlatiladi.
import raw from './uni_addresses.json';
import { UNIVERSITIES } from './rankdata';

interface AddrRow {
  address_en: string | null; address_local: string | null; postal_code: string | null;
  lat: number | null; lng: number | null; coord_source: string | null; coord_approx: boolean;
  source_url: string | null; source_type: 'official' | 'other' | null; note: string | null; checked: string;
}
const ADDR = raw as Record<string, AddrRow>;

export interface UniLocation {
  lat: number | null; lng: number | null;
  approx: boolean;              // true — shahar markazi yoki xarita markazi
  addressEn: string | null; addressLocal: string | null; postal: string | null;
  sourceUrl: string | null; sourceType: 'official' | 'other' | null; checked: string | null;
}

export function uniLocation(id: string): UniLocation {
  const u = UNIVERSITIES.find((x) => x.id === id);
  const a = ADDR[id];
  let lat: number | null = null, lng: number | null = null, approx = true;
  if (a && typeof a.lat === 'number' && typeof a.lng === 'number') {
    lat = a.lat; lng = a.lng; approx = !!a.coord_approx;
  } else if (u && typeof u.latitude === 'number' && typeof u.longitude === 'number') {
    lat = u.latitude; lng = u.longitude; approx = true;
  }
  return {
    lat, lng, approx,
    addressEn: a?.address_en ?? null, addressLocal: a?.address_local ?? null, postal: a?.postal_code ?? null,
    sourceUrl: a?.source_url ?? null, sourceType: a?.source_type ?? null, checked: a?.checked ?? null,
  };
}
