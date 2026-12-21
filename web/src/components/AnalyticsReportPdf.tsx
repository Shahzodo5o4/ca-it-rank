import React from 'react';
import {
  BarChart, Bar, LineChart, Line, Cell, LabelList, XAxis, YAxis, CartesianGrid, Legend,
} from 'recharts';
import { UNIVERSITIES, PILLARS, INDICATORS, META } from '../data/rankdata';
import {
  COUNTRY_ORDER, REGION_AGG, COUNTRY_AGG, STATUS, VERIFIED_COUNTS, trendRows,
} from '../data/analytics';

// ─────────────────────────────────────────────────────────────────────────────
// CA-IT Rank — mintaqaviy tahlil PDF hisoboti (A4, 4 sahifa).
// Barcha raqamlar rasmiy tsikl natijasidan (rankdata.ts) va tekshirilgan
// yillik qiymatlardan olinadi. Tahlil sahifasidagi ranglar bilan bir xil.
// ─────────────────────────────────────────────────────────────────────────────

type PdfLang = 'UZ' | 'EN' | 'RU';
const PAGE_W = 794;
const PAGE_H = 1123;
// Tahlil sahifasidagi (mamlakat nomi alifbosi bo'yicha) ranglar
const CC_COLOR: Record<string, string> = { KZ: '#2563EB', KG: '#14B8A6', TJ: '#7C3AED', TM: '#F59E0B', UZ: '#EF4444' };
const REGION_C = '#64748B';

const T = {
  UZ: {
    title: 'Mintaqaviy tahlil hisoboti', sub: 'Markaziy Osiyo IT universitetlari — umumiy natijalar va ilmiy ko\'rsatkichlar',
    cycle: 'Nol tsikl (texnik sinov)', period: 'Nashrlar davri',
    kAvg: "O'rtacha ball", kMed: 'Median ball', kMax: 'Maksimal ball', kPart: 'Ishtirokchilar',
    kDev: 'Rivojlanayotgan', kExc: 'Chiqarilgan', kScan: "Ko'rib chiqilgan", kInd: 'Faol indikatorlar',
    kPubs: 'IT nashrlar (PALL)', kCits: 'Iqtiboslar (C)', kCpp: 'Bir maqolaga iqtibos', kOa: 'Ochiq kirish ulushi', kCountries: 'Mamlakatlar',
    countries: 'Mamlakatlar kesimida', country: 'Mamlakat', region: 'Mintaqa',
    colN: 'OTM', colAvg: "O'rtacha", colMed: 'Median', colMax: 'Maks.', colPubs: 'PALL', colCits: 'C', colPpu: 'PALL / OTM', colCpp: 'C / PALL', colOa: 'OA %',
    tmNote: 'Turkmaniston bitta OTM bilan ifodalangan (n=1) — solishtirishda ehtiyot bo\'ling.',
    heat: 'Mamlakatlar va ustunlar', heatSub: 'Ustun maksimaliga nisbatan o\'rtacha natija, %',
    cmp: "O'rtacha, median va maksimal ball", cpp: "Bir maqolaga o'rtacha iqtibos", pubsTot: 'Jami IT nashrlar', citsTot: 'Jami iqtiboslar',
    ppu: "Bir OTMga o'rtacha nashr", cpu: "Bir OTMga o'rtacha iqtibos",
    trend: 'Nashrlar trendi (2021–2025)', trendC: 'Iqtiboslar trendi (2021–2025)', topP: 'Ustunlar bo\'yicha Top-5', topPSub: 'Ustun maksimaliga nisbatan natija, %', topC: 'Mamlakatlar bo\'yicha Top-5', topCSub: 'Umumiy ball; # — mintaqadagi o\'rin', only: (n: number) => `Mamlakatda jami ${n} ta OTM`,
    trendNote: (p: number, c: number) => `Faqat yillik taqsimoti tekshirilgan OTMlar: nashrlar ${p}/${UNIVERSITIES.length}, iqtiboslar ${c}/${UNIVERSITIES.length}. Qiymatlar mamlakat OTMlari bo'yicha yig'indi.`,
    citNote: "Iqtiboslar maqola chiqqan yil bo'yicha hisoblanadi: eski maqolalar ko'proq vaqt iqtibos to'plagan, shuning uchun so'nggi yillarda pasayish tabiiy.",
    dist: 'Ballar taqsimoti', distSub: 'Har bir oraliqdagi OTMlar soni',
    top: 'Top-10 universitetlar', rank: '#', uni: 'Universitet', score: 'Ball',
    method: 'Usul va manbalar',
    methodText: "Ballar 13 ta indikator bo'yicha hisoblanadi; har bir indikator mintaqadagi eng yuqori natijalarga (95-protsentil) nisbatan baholanadi. Ilmiy ko'rsatkichlar OpenAlex (2021–2025, IT sohalari), identifikatorlar ROR, raqamli infratuzilma ochiq veb-skanerlash orqali olingan. Mamlakat qiymatlari shu mamlakat OTMlarining yig'indisi yoki o'rtachasidir.",
    generated: 'Hisobot yaratilgan sana', license: "Ma'lumotlar CC BY 4.0 litsenziyasi ostida", page: 'Sahifa',
    months: ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentyabr', 'oktyabr', 'noyabr', 'dekabr'],
    names: { KZ: "Qozog'iston", UZ: "O'zbekiston", KG: "Qirg'iziston", TJ: 'Tojikiston', TM: 'Turkmaniston' } as Record<string, string>,
  },
  EN: {
    title: 'Regional analytics report', sub: 'Central Asian IT universities — overall results and research indicators',
    cycle: 'Zero cycle (technical trial)', period: 'Publication period',
    kAvg: 'Average score', kMed: 'Median score', kMax: 'Maximum score', kPart: 'Participants',
    kDev: 'Developing', kExc: 'Excluded', kScan: 'Screened', kInd: 'Active indicators',
    kPubs: 'IT publications (PALL)', kCits: 'Citations (C)', kCpp: 'Citations per paper', kOa: 'Open-access share', kCountries: 'Countries',
    countries: 'By country', country: 'Country', region: 'Region',
    colN: 'HEIs', colAvg: 'Average', colMed: 'Median', colMax: 'Max', colPubs: 'PALL', colCits: 'C', colPpu: 'PALL / HEI', colCpp: 'C / PALL', colOa: 'OA %',
    tmNote: 'Turkmenistan is represented by a single HEI (n=1) — compare with care.',
    heat: 'Countries and pillars', heatSub: 'Mean result as % of the pillar maximum',
    cmp: 'Average, median and maximum score', cpp: 'Average citations per paper', pubsTot: 'Total IT publications', citsTot: 'Total citations',
    ppu: 'Average publications per HEI', cpu: 'Average citations per HEI',
    trend: 'Publication trend (2021–2025)', trendC: 'Citation trend (2021–2025)', topP: 'Top-5 by pillar', topPSub: 'Result as % of the pillar maximum', topC: 'Top-5 by country', topCSub: 'Total score; # — regional rank', only: (n: number) => `${n} HEI(s) in the country`,
    trendNote: (p: number, c: number) => `Only HEIs with a verified yearly split: publications ${p}/${UNIVERSITIES.length}, citations ${c}/${UNIVERSITIES.length}. Values are sums over the country's HEIs.`,
    citNote: 'Citations are counted by publication year: older papers have had longer to be cited, so a decline in recent years is natural.',
    dist: 'Score distribution', distSub: 'Number of HEIs per band',
    top: 'Top-10 universities', rank: '#', uni: 'University', score: 'Score',
    method: 'Method and sources',
    methodText: 'Scores are computed from 13 indicators; each indicator is scored relative to the top results in the region (95th percentile). Research indicators come from OpenAlex (2021–2025, IT fields), identifiers from ROR, digital infrastructure from open web scanning. Country values are sums or means over that country\'s HEIs.',
    generated: 'Report generated on', license: 'Data licensed under CC BY 4.0', page: 'Page',
    months: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    names: { KZ: 'Kazakhstan', UZ: 'Uzbekistan', KG: 'Kyrgyzstan', TJ: 'Tajikistan', TM: 'Turkmenistan' } as Record<string, string>,
  },
  RU: {
    title: 'Региональный аналитический отчёт', sub: 'IT-университеты Центральной Азии — общие результаты и научные показатели',
    cycle: 'Нулевой цикл (технический тест)', period: 'Период публикаций',
    kAvg: 'Средний балл', kMed: 'Медианный балл', kMax: 'Максимальный балл', kPart: 'Участники',
    kDev: 'Развивающиеся', kExc: 'Исключены', kScan: 'Рассмотрено', kInd: 'Активные индикаторы',
    kPubs: 'IT-публикации (PALL)', kCits: 'Цитирования (C)', kCpp: 'Цитирований на статью', kOa: 'Доля открытого доступа', kCountries: 'Страны',
    countries: 'По странам', country: 'Страна', region: 'Регион',
    colN: 'Вузы', colAvg: 'Средний', colMed: 'Медиана', colMax: 'Макс.', colPubs: 'PALL', colCits: 'C', colPpu: 'PALL / вуз', colCpp: 'C / PALL', colOa: 'OA %',
    tmNote: 'Туркменистан представлен одним вузом (n=1) — сравнивайте осторожно.',
    heat: 'Страны и столпы', heatSub: 'Средний результат, % от максимума столпа',
    cmp: 'Средний, медианный и максимальный балл', cpp: 'Среднее число цитирований на статью', pubsTot: 'Всего IT-публикаций', citsTot: 'Всего цитирований',
    ppu: 'Среднее число публикаций на вуз', cpu: 'Среднее число цитирований на вуз',
    trend: 'Тренд публикаций (2021–2025)', trendC: 'Тренд цитирований (2021–2025)', topP: 'Топ-5 по столпам', topPSub: 'Результат, % от максимума столпа', topC: 'Топ-5 по странам', topCSub: 'Общий балл; # — место в регионе', only: (n: number) => `Всего вузов в стране: ${n}`,
    trendNote: (p: number, c: number) => `Только вузы с проверенным распределением по годам: публикации ${p}/${UNIVERSITIES.length}, цитирования ${c}/${UNIVERSITIES.length}. Значения — суммы по вузам страны.`,
    citNote: 'Цитирования считаются по году публикации: старые статьи дольше набирали цитирования, поэтому снижение в последние годы естественно.',
    dist: 'Распределение баллов', distSub: 'Число вузов в каждом диапазоне',
    top: 'Топ-10 университетов', rank: '№', uni: 'Университет', score: 'Балл',
    method: 'Методика и источники',
    methodText: 'Баллы рассчитываются по 13 индикаторам; каждый индикатор оценивается относительно лучших результатов в регионе (95-й перцентиль). Научные показатели — OpenAlex (2021–2025, IT-направления), идентификаторы — ROR, цифровая инфраструктура — открытое веб-сканирование. Значения по странам — суммы или средние по вузам страны.',
    generated: 'Дата формирования отчёта', license: 'Данные распространяются по лицензии CC BY 4.0', page: 'Страница',
    months: ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'],
    names: { KZ: 'Казахстан', UZ: 'Узбекистан', KG: 'Кыргызстан', TJ: 'Таджикистан', TM: 'Туркменистан' } as Record<string, string>,
  },
};

const nf = (n: number) => Math.round(n).toLocaleString('en-US').replace(/,/g, '\u00A0');
// Uzun nomni chegaralash (PDFda joy cheklangan, lekin qisqartma yolg'iz tushunarsiz)
const clip = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).trimEnd() + '\u2026' : s);
const pname = (p: any, lang: PdfLang) => (lang === 'EN' ? p.name_en : lang === 'RU' ? p.name_ru : p.name_uz);

export const AnalyticsReportPdf: React.FC<{ lang: string }> = ({ lang: raw }) => {
  const lang: PdfLang = raw === 'EN' || raw === 'RU' ? raw : 'UZ';
  const L = T[lang];
  const d = new Date();
  const today = lang === 'EN' ? `${L.months[d.getMonth()]} ${d.getDate()}, ${d.getFullYear()}`
    : lang === 'RU' ? `${d.getDate()} ${L.months[d.getMonth()]} ${d.getFullYear()} г.` : `${d.getFullYear()}-yil ${d.getDate()}-${L.months[d.getMonth()]}`;
  const lbl = (cc: string) => `${cc} (n=${COUNTRY_AGG.find((c) => c.key === cc)?.n ?? 0})`;
  const regionLbl = `CA (n=${REGION_AGG.n})`;
  const top = [...UNIVERSITIES].sort((a, b) => a.rank - b.rank).slice(0, 10);

  const page: React.CSSProperties = {
    width: PAGE_W, height: PAGE_H, padding: '40px 46px 32px', boxSizing: 'border-box', display: 'flex', flexDirection: 'column',
    background: '#fff', overflow: 'hidden', breakAfter: 'page', pageBreakAfter: 'always', position: 'relative',
  };
  const Footer = ({ n }: { n: number }) => (
    <div className="mt-auto pt-3 border-t border-slate-200 flex justify-between text-[10px] text-slate-400">
      <span><b className="text-slate-500">CA-IT RANK</b> · {L.title} · {L.generated}: {today}</span>
      <span>{L.page} {n} / 4</span>
    </div>
  );
  const H = ({ children, sub }: { children: React.ReactNode; sub?: string }) => (
    <div className="mb-2">
      <h2 className="text-[13px] font-extrabold text-[#0F172A]">{children}</h2>
      {sub && <p className="text-[10px] text-slate-500">{sub}</p>}
    </div>
  );
  const Box = ({ children, className = '' }: { children: React.ReactNode; className?: string }) => (
    <div className={`rounded-xl border border-slate-200 p-3 ${className}`}>{children}</div>
  );

  const kpis = [
    { l: L.kAvg, v: REGION_AGG.avg.toFixed(1) },
    { l: L.kMax, v: REGION_AGG.max.toFixed(1), s: (() => { const u = top[0]; return `${u.short} · ${clip(u.name, 34)}`; })() },
    { l: L.kPubs, v: nf(REGION_AGG.pubs) },
    { l: L.kCits, v: nf(REGION_AGG.cits) },
    { l: L.kPart, v: `${STATUS.participants} / ${STATUS.scanned}`, s: `${L.kDev}: ${STATUS.developing} · ${L.kExc}: ${STATUS.excluded}` },
    { l: L.kCountries, v: String(COUNTRY_ORDER.length), s: COUNTRY_ORDER.join(' · ') },
    { l: L.kOa, v: REGION_AGG.oaShare !== null ? `${REGION_AGG.oaShare.toFixed(1)}%` : '—' },
    { l: L.kCpp, v: REGION_AGG.cpp !== null ? REGION_AGG.cpp.toFixed(2) : '—' },
  ];

  const barData = [...COUNTRY_AGG.map((c) => ({ key: c.key, name: lbl(c.key), color: CC_COLOR[c.key], ...c })),
    { key: 'REGION', name: regionLbl, color: REGION_C, ...REGION_AGG }];
  const countryOnly = barData.filter((b) => b.key !== 'REGION');
  const Tick = (p: any) => {
    const m = String(p.payload?.value ?? '').match(/^(.*?)\s*(\(n=\d+\))$/);
    return (
      <g transform={`translate(${p.x},${p.y})`}>
        <text dy={11} textAnchor="middle" fontSize={9.5} fill="#475569">{m ? m[1] : p.payload?.value}</text>
        {m && <text dy={22} textAnchor="middle" fontSize={8.5} fill="#94A3B8">{m[2]}</text>}
      </g>
    );
  };
  const MiniBar = ({ data, dataKey, w, h, digits = 0 }: { data: any[]; dataKey: string; w: number; h: number; digits?: number }) => (
    <BarChart width={w} height={h} data={data} margin={{ top: 16, right: 6, left: -6, bottom: 0 }}>
      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
      <XAxis dataKey="name" tick={<Tick />} interval={0} height={32} />
      <YAxis tick={{ fontSize: 8.5, fill: '#64748B' }} width={50} tickFormatter={(v) => (digits ? String(v) : nf(v))} />
      <Bar dataKey={dataKey} radius={[3, 3, 0, 0]} isAnimationActive={false}>
        {data.map((x, i) => <Cell key={i} fill={x.color} />)}
        <LabelList dataKey={dataKey} position="top" style={{ fontSize: 9, fontWeight: 700, fill: '#0F172A' }}
          formatter={(v: number) => (digits ? v.toFixed(digits) : nf(v))} />
      </Bar>
    </BarChart>
  );

  const TrendChart = ({ metric }: { metric: 'pubs' | 'cits' }) => (
    <LineChart width={330} height={196} data={trendRows(metric, false)} margin={{ top: 8, right: 10, left: -4, bottom: 0 }}>
      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
      <XAxis dataKey="year" tick={{ fontSize: 9, fill: '#64748B' }} />
      <YAxis tick={{ fontSize: 8.5, fill: '#64748B' }} width={46} tickFormatter={(v) => nf(v)} />
      {COUNTRY_ORDER.map((cc) => (
        <Line key={cc} dataKey={cc} name={lbl(cc)} stroke={CC_COLOR[cc]} strokeWidth={2} dot={{ r: 2.5 }} isAnimationActive={false} />
      ))}
      <Legend wrapperStyle={{ fontSize: 9 }} iconSize={8} />
    </LineChart>
  );

  // PDFda hover yo'q, shuning uchun trend qiymatlari jadval bilan beriladi
  const TrendTable = ({ metric }: { metric: 'pubs' | 'cits' }) => {
    const rows = trendRows(metric, false) as any[];
    return (
      <table className="w-full border-collapse text-[8.5px] mt-1">
        <thead>
          <tr className="bg-slate-50">
            <th className="text-left px-1 py-[2px] font-bold text-slate-500 border-b border-slate-200">{L.country}</th>
            {rows.map((r) => (
              <th key={r.year} className="text-right px-1 py-[2px] font-bold text-slate-500 border-b border-slate-200">{r.year}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {COUNTRY_ORDER.map((cc) => (
            <tr key={cc} className="border-b border-slate-100 last:border-0">
              <td className="px-1 py-[2px] font-bold" style={{ color: CC_COLOR[cc] }}>{cc}</td>
              {rows.map((r) => (
                <td key={r.year} className="px-1 py-[2px] text-right font-mono text-slate-600">{typeof r[cc] === 'number' ? nf(r[cc]) : '\u2014'}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    );
  };

  const pillarTop = PILLARS.map((p, i) => ({
    p, i, rows: [...UNIVERSITIES].sort((a, b) => b.p[i] - a.p[i]).slice(0, 5),
  }));
  const countryTop = COUNTRY_ORDER.map((cc) => {
    const list = UNIVERSITIES.filter((u) => u.countryCode === cc).sort((a, b) => a.rank - b.rank);
    return { cc, n: list.length, rows: list.slice(0, 5) };
  });
  const MiniTable = ({ title, color, rows, value, badge, foot }: {
    title: string; color: string; rows: typeof UNIVERSITIES; value: (u: (typeof UNIVERSITIES)[number]) => string;
    badge: (u: (typeof UNIVERSITIES)[number]) => string; foot?: string;
  }) => (
    <div className="rounded-xl border border-slate-200 overflow-hidden">
      <div className="px-3 py-1.5 text-[10.5px] font-extrabold text-white" style={{ background: color }}>{title}</div>
      <table className="w-full text-[10px]">
        <tbody>
          {rows.map((u, k) => (
            <tr key={u.id} className="border-b border-slate-100 last:border-0">
              <td className="py-[5px] pl-3 w-5 font-bold text-slate-400">{k + 1}</td>
              <td className="py-[5px] pr-1">
                <span className="font-bold text-[#0F172A]">{u.short}</span>
                <span className="ml-1 text-[8px] font-bold px-1 rounded bg-slate-100 text-slate-500">{badge(u)}</span>
                <span className="block text-[8px] text-slate-500 leading-tight">{clip(u.name, 44)}</span>
              </td>
              <td className="py-[5px] pr-3 text-right align-top font-black text-[#0F172A]">{value(u)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {foot && <div className="px-3 py-1 text-[8.5px] text-amber-700 bg-amber-50">{foot}</div>}
    </div>
  );

  const bins = [
    { label: '<40', min: 0, max: 40 }, { label: '40–49', min: 40, max: 50 }, { label: '50–59', min: 50, max: 60 },
    { label: '60–69', min: 60, max: 70 }, { label: '70–79', min: 70, max: 80 }, { label: '80–100', min: 80, max: 101 },
  ].map((b, i) => ({ name: b.label, count: UNIVERSITIES.filter((u) => u.total >= b.min && u.total < b.max).length, fill: ['#EDE9FE', '#DDD6FE', '#C4B5FD', '#A78BFA', '#8B5CF6', '#7C3AED'][i] }));

  return (
    <div data-pdf-ready="1" style={{ width: PAGE_W, margin: '0 auto', background: '#fff' }}>
      <style>{`@page { size: A4; margin: 0; } html, body { margin: 0; padding: 0; background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; }`}</style>

      {/* ═══════ 1-SAHIFA ═══════ */}
      <section style={page}>
        <div className="flex justify-between items-start pb-3 border-b-2 border-[#1E3A8A] mb-4">
          <div>
            <div className="text-[18px] font-black tracking-tight text-[#0F172A]">CA-IT <span className="text-[#2563EB]">RANK</span></div>
            <h1 className="text-[20px] font-extrabold text-[#0F172A] mt-1">{L.title}</h1>
            <p className="text-[11px] text-slate-500">{L.sub}</p>
          </div>
          <div className="text-right text-[10px] text-slate-500">
            <div className="font-bold text-slate-700">{L.cycle}</div>
            <div>{L.period}: {META.pubPeriod}</div>
          </div>
        </div>

        <div className="grid grid-cols-4 gap-2 mb-3">
          {kpis.map((k) => (
            <div key={k.l} className="rounded-lg bg-slate-50 border border-slate-100 px-3 py-2">
              <div className="text-[9px] uppercase tracking-wider font-bold text-slate-400">{k.l}</div>
              <div className="text-[18px] font-black text-[#0F172A] leading-tight">{k.v}</div>
              {k.s && <div className="text-[9px] text-slate-500">{k.s}</div>}
            </div>
          ))}
        </div>

        <H>{L.countries}</H>
        <table className="w-full text-[10.5px] mb-1">
          <thead>
            <tr className="bg-slate-50 text-slate-500 font-bold text-[9.5px] uppercase">
              {[L.country, L.colN, L.colAvg, L.colMed, L.colMax, L.colPubs, L.colCits, L.colPpu, L.colCpp, L.colOa].map((h, i) => (
                <th key={h} className={`py-1.5 px-2 ${i === 0 ? 'text-left' : 'text-right'}`}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {barData.map((c) => (
              <tr key={c.key} className={`border-b border-slate-100 ${c.key === 'REGION' ? 'font-bold bg-slate-50' : ''}`}>
                <td className="py-1.5 px-2">
                  <span className="inline-block w-2 h-2 rounded-full mr-1.5" style={{ background: c.color }} />
                  {c.key === 'REGION' ? L.region : L.names[c.key]}
                </td>
                <td className={`py-1.5 px-2 text-right ${c.n < 3 ? 'text-amber-600 font-bold' : ''}`}>{c.n}</td>
                <td className="py-1.5 px-2 text-right">{c.avg.toFixed(1)}</td>
                <td className="py-1.5 px-2 text-right">{c.med.toFixed(1)}</td>
                <td className="py-1.5 px-2 text-right">{c.max.toFixed(1)}</td>
                <td className="py-1.5 px-2 text-right">{nf(c.pubs)}</td>
                <td className="py-1.5 px-2 text-right">{nf(c.cits)}</td>
                <td className="py-1.5 px-2 text-right">{nf(c.pubsPerUni)}</td>
                <td className="py-1.5 px-2 text-right">{c.cpp !== null ? c.cpp.toFixed(2) : '—'}</td>
                <td className="py-1.5 px-2 text-right">{c.oaShare !== null ? c.oaShare.toFixed(1) : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="text-[9px] text-amber-700 mb-3">{L.tmNote}</p>

        <H sub={L.heatSub}>{L.heat}</H>
        <table className="w-full border-separate mb-3" style={{ borderSpacing: 2 }}>
          <thead>
            <tr>
              <th />
              {COUNTRY_ORDER.map((cc) => (
                <th key={cc} className="text-[10px] font-bold text-slate-600">{cc}<div className="text-[8.5px] font-medium text-slate-400">n={COUNTRY_AGG.find((c) => c.key === cc)?.n}</div></th>
              ))}
            </tr>
          </thead>
          <tbody>
            {PILLARS.map((p, i) => (
              <tr key={p.id}>
                <td className="text-[10px] font-semibold text-slate-700 pr-2 whitespace-nowrap">{p.id}. {pname(p, lang)}</td>
                {COUNTRY_ORDER.map((cc) => {
                  const list = UNIVERSITIES.filter((u) => u.countryCode === cc);
                  const v = list.reduce((s, u) => s + u.p[i], 0) / (list.length || 1);
                  const hue = [220, 160, 280, 20, 320][i];
                  const light = 95 - Math.pow(Math.min(1, v / 100), 0.6) * 40;
                  return (
                    <td key={cc} className="h-6 rounded-md text-center text-[10.5px] font-bold text-slate-800" style={{ background: `hsl(${hue}, 85%, ${light}%)` }}>
                      {v.toFixed(1)}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>

        <div className="grid grid-cols-2 gap-3">
          <Box>
            <H>{L.cmp}</H>
            <BarChart width={320} height={175} data={countryOnly} margin={{ top: 22, right: 4, left: -14, bottom: 0 }} barGap={1}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
              <XAxis dataKey="name" tick={<Tick />} interval={0} height={32} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 9, fill: '#64748B' }} />
              <Bar dataKey="avg" name={L.colAvg} fill="#2563EB" radius={[3, 3, 0, 0]} isAnimationActive={false}>
                <LabelList dataKey="avg" position="top" angle={-90} offset={16} style={{ fontSize: 7.5, fontWeight: 700, fill: '#1E3A8A' }} formatter={(v: number) => v.toFixed(1)} />
              </Bar>
              <Bar dataKey="med" name={L.colMed} fill="#14B8A6" radius={[3, 3, 0, 0]} isAnimationActive={false}>
                <LabelList dataKey="med" position="top" angle={-90} offset={16} style={{ fontSize: 7.5, fontWeight: 700, fill: '#0F766E' }} formatter={(v: number) => v.toFixed(1)} />
              </Bar>
              <Bar dataKey="max" name={L.colMax} fill="#7C3AED" radius={[3, 3, 0, 0]} isAnimationActive={false}>
                <LabelList dataKey="max" position="top" angle={-90} offset={16} style={{ fontSize: 7.5, fontWeight: 700, fill: '#5B21B6' }} formatter={(v: number) => v.toFixed(1)} />
              </Bar>
              <Legend wrapperStyle={{ fontSize: 9 }} iconSize={8} />
            </BarChart>
          </Box>
          <Box>
            <H>{L.cpp}</H>
            <MiniBar data={barData} dataKey="cpp" w={320} h={165} digits={2} />
          </Box>
        </div>
        <Footer n={1} />
      </section>

      {/* ═══════ 2-SAHIFA ═══════ */}
      <section style={page}>
        <div className="grid grid-cols-2 gap-3 mb-3">
          <Box><H>{L.pubsTot}</H><MiniBar data={countryOnly} dataKey="pubs" w={320} h={210} /></Box>
          <Box><H>{L.citsTot}</H><MiniBar data={countryOnly} dataKey="cits" w={320} h={210} /></Box>
          <Box><H>{L.ppu}</H><MiniBar data={barData} dataKey="pubsPerUni" w={320} h={210} /></Box>
          <Box><H>{L.cpu}</H><MiniBar data={barData} dataKey="citsPerUni" w={320} h={210} /></Box>
        </div>
        <div className="grid grid-cols-2 gap-3 mb-2">
          <Box><H>{L.trend}</H><TrendChart metric="pubs" /><TrendTable metric="pubs" /></Box>
          <Box><H>{L.trendC}</H><TrendChart metric="cits" /><TrendTable metric="cits" /></Box>
        </div>
        <p className="text-[9.5px] text-slate-500 leading-snug">{L.trendNote(VERIFIED_COUNTS.pubs, VERIFIED_COUNTS.cits)}</p>
        <p className="text-[9.5px] text-slate-500 leading-snug mt-1">{L.citNote}</p>
        <Footer n={2} />
      </section>

      {/* ═══════ 3-SAHIFA ═══════ */}
      <section style={page}>
        <div className="grid grid-cols-2 gap-3 mb-3">
          <Box>
            <H sub={L.distSub}>{L.dist}</H>
            <BarChart width={320} height={200} data={bins} margin={{ top: 16, right: 6, left: -18, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
              <XAxis dataKey="name" tick={{ fontSize: 9.5, fill: '#0F172A', fontWeight: 700 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 9, fill: '#64748B' }} />
              <Bar dataKey="count" radius={[3, 3, 0, 0]} isAnimationActive={false}>
                {bins.map((b, i) => <Cell key={i} fill={b.fill} />)}
                <LabelList dataKey="count" position="top" style={{ fontSize: 10, fontWeight: 700, fill: '#0F172A', stroke: 'none' }} />
              </Bar>
            </BarChart>
          </Box>
          <Box>
            <H>{L.top}</H>
            <table className="w-full text-[10.5px]">
              <thead>
                <tr className="text-slate-400 text-[9px] uppercase font-bold border-b border-slate-200">
                  <th className="py-1 text-left">{L.rank}</th><th className="py-1 text-left">{L.uni}</th><th className="py-1 text-right">{L.score}</th>
                </tr>
              </thead>
              <tbody>
                {top.map((u) => (
                  <tr key={u.id} className="border-b border-slate-100">
                    <td className="py-[5px] font-bold text-slate-500">{u.rank}</td>
                    <td className="py-[5px]">
                      <span className="font-bold text-[#0F172A]">{u.short}</span>
                      <span className="ml-1.5 text-[8.5px] font-bold px-1 py-px rounded bg-blue-50 text-[#1E3A8A] border border-blue-100">{u.countryCode}</span>
                      <span className="block text-[8.5px] text-slate-500 leading-tight">{clip(u.name, 52)}</span>
                    </td>
                    <td className="py-[5px] text-right font-black text-[#2563EB]">{u.total.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Box>
        </div>

        <H sub={L.topPSub}>{L.topP}</H>
        <div className="grid grid-cols-3 gap-2.5 mb-3">
          {pillarTop.map(({ p, i, rows }) => (
            <MiniTable key={p.id} title={`${p.id}. ${pname(p, lang)}`} color={['#1E3A8A', '#0D9488', '#7C3AED', '#D97706', '#0891B2'][i]}
              rows={rows} value={(u) => `${u.p[i].toFixed(0)}%`} badge={(u) => u.countryCode} />
          ))}
        </div>
        <Footer n={3} />
      </section>

      {/* ═══════ 4-SAHIFA ═══════ */}
      <section style={{ ...page, breakAfter: 'auto', pageBreakAfter: 'auto' }}>
        <H sub={L.topCSub}>{L.topC}</H>
        <div className="grid grid-cols-3 gap-2.5 mb-4">
          {countryTop.map(({ cc, n, rows }) => (
            <MiniTable key={cc} title={`${L.names[cc]} (n=${n})`} color={CC_COLOR[cc]}
              rows={rows} value={(u) => u.total.toFixed(1)} badge={(u) => `#${u.rank}`}
              foot={n < 5 ? L.only(n) : undefined} />
          ))}
        </div>

        <div className="rounded-xl bg-slate-50 border border-slate-100 p-4">
          <h3 className="text-[12px] font-extrabold text-[#0F172A] mb-1">{L.method}</h3>
          <p className="text-[10px] text-slate-600 leading-relaxed">{L.methodText}</p>
          <p className="text-[10px] text-slate-500 mt-2">{L.generated}: <b>{today}</b> · {L.license}</p>
        </div>
        <Footer n={4} />
      </section>
    </div>
  );
};
