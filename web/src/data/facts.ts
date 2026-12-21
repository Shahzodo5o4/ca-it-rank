// Universitet haqida ma'lumot uchun ko'rsatkichlar: talabalar, professor-o'qituvchilar, IT bakalavr dasturlari.
// Ball hisobiga KIRMAYDI. Har bir qiymat manbasi (URL) bilan: rasmiy sayt, akkreditatsiya hisoboti,
// davlat reyestri yoki (keyinchalik) universitet kabineti orqali hujjat bilan kiritilgan qiymat.
// Manba: data/uni_facts.csv (tekshirilgan: 2026-09-21). Topilmagan qiymat — null, taxmin qilinmaydi.
import raw from './uni_facts.json';

export type FactField = 'students' | 'academic_staff' | 'it_programs';
export type FactSource = 'official_site' | 'accreditation_report' | 'registry' | 'news' | 'wikidata' | 'university_cabinet';

export interface Fact {
  value: number;
  qualifier: '=' | '>=';
  year: string | null;
  sourceType: FactSource;
  sourceUrl: string;
  checked: string;
}

const DATA = raw as Record<string, Partial<Record<FactField, Fact>>>;

export function uniFact(rorId: string, field: FactField): Fact | null {
  return DATA[rorId]?.[field] ?? null;
}

export const fmtFact = (f: Fact) =>
  `${f.value.toLocaleString('en-US').replace(/,/g, ' ')}${f.qualifier === '>=' ? '+' : ''}`;

export const sourceLabel = (t: FactSource, lang: 'UZ' | 'EN' | 'RU') => {
  const L = {
    official_site: ['rasmiy sayt', 'official website', 'официальный сайт'],
    accreditation_report: ['akkreditatsiya hisoboti', 'accreditation report', 'отчёт аккредитации'],
    registry: ['davlat reyestri', 'state registry', 'гос. реестр'],
    news: ['davlat axborot agentligi', 'state news agency', 'гос. информагентство'],
    wikidata: ['Wikidata', 'Wikidata', 'Wikidata'],
    university_cabinet: ['universitet kabineti', 'university cabinet', 'кабинет университета'],
  }[t] || [t, t, t];
  return lang === 'EN' ? L[1] : lang === 'RU' ? L[2] : L[0];
};
