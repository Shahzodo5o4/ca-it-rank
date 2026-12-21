// Tahlil sahifasi va tahlil PDF hisoboti uchun umumiy hisob-kitoblar.
// Barcha qiymatlar rankdata.ts (rasmiy natija) va research_by_year.json
// (tekshirilgan yillik qiymatlar) dan olinadi — hech narsa taxmin qilinmaydi.
import { UNIVERSITIES, PILLARS, META, University } from './rankdata';
import { researchByYear, YEARS } from './research';
import caMap from './ca_map.json';

export type L3 = 'UZ' | 'EN' | 'RU';

// Mamlakatlar tartibi (OTM soni bo'yicha) va rang-ko'rish nuqsoniga tekshirilgan
// kategorik palitra (dataviz validator: CVD ΔE >= 9, normal ΔE >= 19).
export const COUNTRY_ORDER = ['KZ', 'UZ', 'KG', 'TJ', 'TM'] as const;
export const COUNTRY_PALETTE: Record<string, string> = {
  KZ: '#2a78d6',
  UZ: '#eb6834',
  KG: '#1baf7a',
  TJ: '#eda100',
  TM: '#e87ba4',
};
export const REGION_COLOR = '#52514e';

export const COUNTRY_LABELS: Record<string, Record<L3, string>> = {
  KZ: { UZ: "Qozog'iston", EN: 'Kazakhstan', RU: 'Казахстан' },
  UZ: { UZ: "O'zbekiston", EN: 'Uzbekistan', RU: 'Узбекистан' },
  KG: { UZ: "Qirg'iziston", EN: 'Kyrgyzstan', RU: 'Кыргызстан' },
  TJ: { UZ: 'Tojikiston', EN: 'Tajikistan', RU: 'Таджикистан' },
  TM: { UZ: 'Turkmaniston', EN: 'Turkmenistan', RU: 'Туркменистан' },
};
export const countryLabel = (cc: string, lang: string) =>
  COUNTRY_LABELS[cc]?.[(lang as L3)] || COUNTRY_LABELS[cc]?.EN || cc;

export const unisOf = (cc: string) => UNIVERSITIES.filter((u) => u.countryCode === cc);

/** Bir maqolaga o'rtacha iqtibos (o'z-o'zini iqtibos ayrilgan C / PALL). */
export const citationsPerPaper = (u: University): number | null =>
  u.metrics.PALL > 0 ? u.metrics.C / u.metrics.PALL : null;

export interface GroupAgg {
  key: string;            // mamlakat kodi yoki 'REGION'
  n: number;
  pubs: number;           // jami PALL
  cits: number;           // jami C
  pubsPerUni: number;
  citsPerUni: number;
  cpp: number | null;     // jami C / jami PALL
  oaShare: number | null; // jami P_OA / jami PALL, %
  avg: number;
  med: number;
  max: number;
}

const median = (xs: number[]) => {
  if (!xs.length) return 0;
  const s = [...xs].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

export function aggregate(key: string, list: University[]): GroupAgg {
  const pubs = list.reduce((s, u) => s + (u.metrics.PALL || 0), 0);
  const cits = list.reduce((s, u) => s + (u.metrics.C || 0), 0);
  const oa = list.reduce((s, u) => s + (u.metrics.P_OA || 0), 0);
  const totals = list.map((u) => u.totalPrecise);
  return {
    key,
    n: list.length,
    pubs,
    cits,
    pubsPerUni: list.length ? pubs / list.length : 0,
    citsPerUni: list.length ? cits / list.length : 0,
    cpp: pubs > 0 ? cits / pubs : null,
    oaShare: pubs > 0 ? (100 * oa) / pubs : null,
    avg: totals.length ? totals.reduce((a, b) => a + b, 0) / totals.length : 0,
    med: median(totals),
    max: totals.length ? Math.max(...totals) : 0,
  };
}

export const REGION_AGG = aggregate('REGION', UNIVERSITIES);
export const COUNTRY_AGG: GroupAgg[] = COUNTRY_ORDER.map((cc) => aggregate(cc, unisOf(cc)));

export const STATUS = (() => {
  const sc = (META as any).statusCounts || {};
  return {
    participants: sc.participant || 0,
    developing: sc.developing_participant || 0,
    excluded: (sc.ineligible || 0) + (sc.absorbed_into_parent || 0) + (sc.opt_out || 0),
    optOut: sc.opt_out || 0,
    ineligible: sc.ineligible || 0,
    absorbed: sc.absorbed_into_parent || 0,
    scanned: META.totalScanned,
  };
})();

// ---------------------------------------------------------------------------
// Yillik agregatlar — faqat tekshiruvdan o'tgan OTMlar qo'shiladi
// ---------------------------------------------------------------------------
export interface YearAgg { year: number; pubs: number; cits: number; cpp: number | null; nPubs: number; nCits: number; }

export function yearlyAgg(list: University[]): YearAgg[] {
  return YEARS.map((y) => {
    let pubs = 0, cits = 0, pubsForCpp = 0, nPubs = 0, nCits = 0;
    for (const u of list) {
      const r = researchByYear(u.id);
      const row = r.rows.find((d) => d.year === y);
      if (!row) continue;
      if (row.publications !== null) { pubs += row.publications; nPubs++; }
      if (row.citations !== null) { cits += row.citations; nCits++; }
      if (row.publications !== null && row.citations !== null) pubsForCpp += row.publications;
    }
    // CPP faqat ikkala qiymati ham tekshirilgan OTMlar bo'yicha
    let citsForCpp = 0;
    for (const u of list) {
      const row = researchByYear(u.id).rows.find((d) => d.year === y);
      if (row && row.publications !== null && row.citations !== null) citsForCpp += row.citations;
    }
    return { year: y, pubs, cits, cpp: pubsForCpp > 0 ? citsForCpp / pubsForCpp : null, nPubs, nCits };
  });
}

export const REGION_YEARLY = yearlyAgg(UNIVERSITIES);
export const COUNTRY_YEARLY: Record<string, YearAgg[]> = Object.fromEntries(
  COUNTRY_ORDER.map((cc) => [cc, yearlyAgg(unisOf(cc))]),
);

export const VERIFIED_COUNTS = {
  pubs: UNIVERSITIES.filter((u) => researchByYear(u.id).pubsVerified).length,
  cits: UNIVERSITIES.filter((u) => researchByYear(u.id).citsVerified).length,
};

/** Trend qatorlari: metric = pubs | cits | cpp; indexed = 2021 = 100. */
export function trendRows(metric: 'pubs' | 'cits' | 'cpp', indexed: boolean) {
  const series: Record<string, YearAgg[]> = { ...COUNTRY_YEARLY, REGION: REGION_YEARLY };
  return YEARS.map((y, i) => {
    const row: Record<string, number | null> & { year: number } = { year: y } as any;
    for (const [key, arr] of Object.entries(series)) {
      const v = arr[i][metric];
      const base = arr[0][metric];
      if (v === null || v === undefined) { row[key] = null; continue; }
      if (indexed) row[key] = base && base > 0 ? Math.round((1000 * v) / base) / 10 : null;
      else row[key] = metric === 'cpp' ? Math.round(v * 100) / 100 : v;
    }
    return row;
  });
}

// ---------------------------------------------------------------------------
// Taqsimot, korrelyatsiya, ishonch oraliqlari
// ---------------------------------------------------------------------------
export const SCORE_BINS = [
  { label: '<30', min: -Infinity, max: 30 },
  { label: '30–39', min: 30, max: 40 },
  { label: '40–49', min: 40, max: 50 },
  { label: '50–59', min: 50, max: 60 },
  { label: '60–69', min: 60, max: 70 },
  { label: '70–79', min: 70, max: 80 },
  { label: '80–100', min: 80, max: Infinity },
];

export function scoreDistribution() {
  return SCORE_BINS.map((b) => {
    const unis = UNIVERSITIES.filter((u) => u.total >= b.min && u.total < b.max).sort((a, c) => c.total - a.total);
    return { label: b.label, count: unis.length, names: unis.map((u) => `${u.short} ${u.total.toFixed(1)}`) };
  });
}

export function pearson(xs: number[], ys: number[]): number {
  const n = xs.length;
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = ys.reduce((a, b) => a + b, 0) / n;
  let sxy = 0, sxx = 0, syy = 0;
  for (let i = 0; i < n; i++) {
    sxy += (xs[i] - mx) * (ys[i] - my);
    sxx += (xs[i] - mx) ** 2;
    syy += (ys[i] - my) ** 2;
  }
  return sxx > 0 && syy > 0 ? sxy / Math.sqrt(sxx * syy) : 0;
}

const rank = (xs: number[]) => {
  const idx = xs.map((v, i) => [v, i] as const).sort((a, b) => a[0] - b[0]);
  const r = new Array(xs.length).fill(0);
  for (let i = 0; i < idx.length; ) {
    let j = i;
    while (j + 1 < idx.length && idx[j + 1][0] === idx[i][0]) j++;
    const avg = (i + j) / 2 + 1;
    for (let k = i; k <= j; k++) r[idx[k][1]] = avg;
    i = j + 1;
  }
  return r;
};
export const spearman = (xs: number[], ys: number[]) => pearson(rank(xs), rank(ys));

/** 5×5 ustunlar korrelyatsiyasi (ustun maksimaliga nisbatan %, reytingdagi OTMlar). */
export const PILLAR_CORR: number[][] = PILLARS.map((_, i) =>
  PILLARS.map((__, j) => pearson(UNIVERSITIES.map((u) => u.p[i]), UNIVERSITIES.map((u) => u.p[j]))),
);

/** Hajm va ball: Spearman ρ (PALL va umumiy ball). */
export const SIZE_SCORE_RHO = spearman(
  UNIVERSITIES.map((u) => u.metrics.PALL),
  UNIVERSITIES.map((u) => u.totalPrecise),
);

export const INDISTINGUISHABLE_COUNT = UNIVERSITIES.filter((u) => (u.indistinguishable_from || []).length > 0).length;

/** Diverging rang: ko'k (+1) — kulrang (0) — qizil (−1). */
export function divergingColor(r: number): string {
  const t = Math.max(-1, Math.min(1, r));
  const mid = [240, 239, 236];
  const pos = [42, 120, 214];
  const neg = [227, 73, 72];
  const to = t >= 0 ? pos : neg;
  const a = Math.abs(t);
  const c = mid.map((m, k) => Math.round(m + (to[k] - m) * a));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}

// ---------------------------------------------------------------------------
// Xarita (Natural Earth 1:50m, oldindan proyeksiyalangan)
// ---------------------------------------------------------------------------
export const CA_MAP = caMap as {
  width: number; height: number; lon0: number; lat1: number; k: number; scale: number;
  countries: { id: string; name: string; code: string | null; d: string }[];
  source: string;
};
export function projectLonLat(lng: number, lat: number): [number, number] {
  return [(lng - CA_MAP.lon0) * CA_MAP.k * CA_MAP.scale, (CA_MAP.lat1 - lat) * CA_MAP.scale];
}
