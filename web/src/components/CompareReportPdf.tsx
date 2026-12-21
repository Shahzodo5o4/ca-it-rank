import React from 'react';
import {
  BarChart, Bar, LabelList, XAxis, YAxis, CartesianGrid, Cell,
  Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
} from 'recharts';
import type { University } from '../data/rankdata';
import { PILLARS, INDICATORS } from '../data/rankdata';
import { researchByYear, YEARS } from '../data/research';

// ─────────────────────────────────────────────────────────────────────────────
// CA-IT Rank — universitetlarni taqqoslash PDF hisoboti (A4, 2 sahifa).
// Barcha grafiklarda qiymatlar raqam bilan yoziladi: PDFda hover yo'q.
// ─────────────────────────────────────────────────────────────────────────────

type PdfLang = 'UZ' | 'EN' | 'RU';
const PAGE_W = 794;
const PAGE_H = 1123;
const COLORS = ['#2563EB', '#F59E0B', '#14B8A6', '#7C3AED', '#EC4899', '#0EA5E9'];

const T = {
  UZ: {
    title: 'Taqqoslash hisoboti', sub: 'Tanlangan universitetlarning ustunlar va indikatorlar bo\'yicha qiyosi',
    cycle: 'Nol tsikl (texnik sinov)', period: 'Nashrlar davri',
    selected: 'Taqqoslanayotgan universitetlar', colShort: 'Qisqartma', colUni: 'Universitet', colCountry: 'Davlat',
    colRank: 'Mintaqa', colCountryRank: 'Davlat', colScore: 'Ball', colCi: '95% ishonch oralig\'i',
    radar: 'Ustunlar bo\'yicha qamrov', radarSub: '5 ta ustun, 100 ballik shkalaga keltirilgan',
    bars: 'Ustunlar bo\'yicha ball', barsSub: 'Har bir ustunda olingan ball',
    pillarTable: 'Ustunlar jadvali', pillarTableSub: 'Olingan ball / ustun maksimali',
    pubs: 'IT nashrlar dinamikasi', cits: 'IT iqtiboslar dinamikasi',
    yearTable: 'Yillar bo\'yicha qiymatlar', noYear: 'yillik taqsimoti tekshirilmagan',
    metrics: 'Asosiy ilmiy ko\'rsatkichlar', oa: 'Ochiq kirish ulushi, %', pall: 'IT nashrlar (PALL)', c: 'Iqtiboslar (C)', cpp: 'Bir maqolaga iqtibos',
    ind: 'Indikatorlar bo\'yicha ballar', indSub: '13 ta indikator — olingan ball va maksimal ball',
    colInd: 'Indikator', colMax: 'Maks.', total: 'JAMI',
    method: 'Usul va manbalar',
    methodText: 'Ballar 13 ta indikator bo\'yicha hisoblanadi; har bir indikator mintaqadagi eng yuqori natijalarga (95-protsentil) nisbatan baholanadi. Ilmiy ko\'rsatkichlar OpenAlex (2021–2025, IT sohalari), identifikatorlar ROR, raqamli infratuzilma ochiq veb-skanerlash orqali olingan. Ishonch oraliqlari kesishgan universitetlar statistik jihatdan farqlanmaydi.',
    generated: 'Hisobot yaratilgan sana', page: 'Sahifa',
    months: ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentyabr', 'oktyabr', 'noyabr', 'dekabr'],
    names: { KZ: "Qozog'iston", UZ: "O'zbekiston", KG: "Qirg'iziston", TJ: 'Tojikiston', TM: 'Turkmaniston' } as Record<string, string>,
  },
  EN: {
    title: 'Comparison report', sub: 'Selected universities compared across pillars and indicators',
    cycle: 'Zero cycle (technical trial)', period: 'Publication period',
    selected: 'Universities compared', colShort: 'Abbr.', colUni: 'University', colCountry: 'Country',
    colRank: 'Region', colCountryRank: 'Country', colScore: 'Score', colCi: '95% confidence interval',
    radar: 'Pillar coverage', radarSub: '5 pillars, normalised to a 100-point scale',
    bars: 'Score by pillar', barsSub: 'Points obtained in each pillar',
    pillarTable: 'Pillar table', pillarTableSub: 'Points obtained / pillar maximum',
    pubs: 'IT publication trend', cits: 'IT citation trend',
    yearTable: 'Values by year', noYear: 'yearly split not verified',
    metrics: 'Key research indicators', oa: 'Open-access share, %', pall: 'IT publications (PALL)', c: 'Citations (C)', cpp: 'Citations per paper',
    ind: 'Scores by indicator', indSub: '13 indicators — points obtained and maximum',
    colInd: 'Indicator', colMax: 'Max', total: 'TOTAL',
    method: 'Method and sources',
    methodText: 'Scores are computed from 13 indicators; each indicator is scored relative to the top results in the region (95th percentile). Research indicators come from OpenAlex (2021–2025, IT fields), identifiers from ROR, digital infrastructure from open web scanning. Universities whose confidence intervals overlap are statistically indistinguishable.',
    generated: 'Report generated on', page: 'Page',
    months: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    names: { KZ: 'Kazakhstan', UZ: 'Uzbekistan', KG: 'Kyrgyzstan', TJ: 'Tajikistan', TM: 'Turkmenistan' } as Record<string, string>,
  },
  RU: {
    title: 'Отчёт о сравнении', sub: 'Сравнение выбранных университетов по столпам и индикаторам',
    cycle: 'Нулевой цикл (технический тест)', period: 'Период публикаций',
    selected: 'Сравниваемые университеты', colShort: 'Сокр.', colUni: 'Университет', colCountry: 'Страна',
    colRank: 'Регион', colCountryRank: 'Страна', colScore: 'Балл', colCi: '95% доверительный интервал',
    radar: 'Охват по столпам', radarSub: '5 столпов, приведено к 100-балльной шкале',
    bars: 'Балл по столпам', barsSub: 'Баллы, полученные в каждом столпе',
    pillarTable: 'Таблица столпов', pillarTableSub: 'Полученные баллы / максимум столпа',
    pubs: 'Динамика IT-публикаций', cits: 'Динамика IT-цитирований',
    yearTable: 'Значения по годам', noYear: 'распределение по годам не проверено',
    metrics: 'Основные научные показатели', oa: 'Доля открытого доступа, %', pall: 'IT-публикации (PALL)', c: 'Цитирования (C)', cpp: 'Цитирований на статью',
    ind: 'Баллы по индикаторам', indSub: '13 индикаторов — полученные и максимальные баллы',
    colInd: 'Индикатор', colMax: 'Макс.', total: 'ИТОГО',
    method: 'Методика и источники',
    methodText: 'Баллы рассчитываются по 13 индикаторам; каждый индикатор оценивается относительно лучших результатов в регионе (95-й перцентиль). Научные показатели — OpenAlex (2021–2025, IT-направления), идентификаторы — ROR, цифровая инфраструктура — открытое веб-сканирование. Университеты с пересекающимися доверительными интервалами статистически неразличимы.',
    generated: 'Дата формирования отчёта', page: 'Страница',
    months: ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'],
    names: { KZ: 'Казахстан', UZ: 'Узбекистан', KG: 'Кыргызстан', TJ: 'Таджикистан', TM: 'Туркменистан' } as Record<string, string>,
  },
};

const nf = (n: number) => Math.round(n).toLocaleString('en-US').replace(/,/g, ' ');
const pname = (p: any, lang: PdfLang) => (lang === 'EN' ? p.name_en : lang === 'RU' ? p.name_ru : p.name_uz);
const iname = (i: any, lang: PdfLang) => (lang === 'EN' ? i.name_en : lang === 'RU' ? i.name_ru : i.name_uz);

export const CompareReportPdf: React.FC<{ unis: University[]; lang: string }> = ({ unis, lang: raw }) => {
  const lang: PdfLang = raw === 'EN' || raw === 'RU' ? raw : 'UZ';
  const L = T[lang];
  const d = new Date();
  const today = lang === 'EN' ? `${L.months[d.getMonth()]} ${d.getDate()}, ${d.getFullYear()}`
    : lang === 'RU' ? `${d.getDate()} ${L.months[d.getMonth()]} ${d.getFullYear()} г.` : `${d.getFullYear()}-yil ${d.getDate()}-${L.months[d.getMonth()]}`;

  // Qisqartmalar takrorlansa aniqlashtiriladi (ComparePage bilan bir xil qoida)
  const labelOf: Record<string, string> = {};
  {
    const cnt: Record<string, number> = {};
    unis.forEach((u) => { cnt[u.short] = (cnt[u.short] || 0) + 1; });
    unis.forEach((u) => { labelOf[u.id] = cnt[u.short] > 1 ? `${u.short} (${u.countryCode})` : u.short; });
  }

  const radarData = PILLARS.map((p, i) => {
    const row: any = { pillar: pname(p, lang) };
    unis.forEach((u) => { row[u.id] = u.p[i]; });
    return row;
  });
  const barData = PILLARS.map((p, i) => {
    const row: any = { pillar: `${['I', 'II', 'III', 'IV', 'V'][i]}` };
    unis.forEach((u) => { row[u.id] = Number((u.praw[i] ?? 0).toFixed(1)); });
    return row;
  });

  const research = unis.map((u) => ({ u, r: researchByYear(u.id) }));
  const metricRows = unis.map((u) => ({
    name: labelOf[u.id],
    oa: u.metrics.PALL > 0 ? Number(((u.metrics.P_OA / u.metrics.PALL) * 100).toFixed(1)) : 0,
    pall: u.metrics.PALL || 0,
    c: u.metrics.C || 0,
    cpp: u.metrics.PALL > 0 ? Number((u.metrics.C / u.metrics.PALL).toFixed(2)) : 0,
  }));

  const page: React.CSSProperties = {
    width: PAGE_W, height: PAGE_H, padding: '40px 46px 32px', boxSizing: 'border-box', display: 'flex', flexDirection: 'column',
    background: '#fff', overflow: 'hidden', breakAfter: 'page', pageBreakAfter: 'always', position: 'relative',
  };
  const Foot = ({ n }: { n: number }) => (
    <div className="mt-auto pt-3 border-t border-slate-200 flex justify-between text-[10px] text-slate-400">
      <span><b className="text-slate-500">CA-IT RANK</b> · {L.title} · {L.generated}: {today}</span>
      <span>{L.page} {n} / 2</span>
    </div>
  );
  const H = ({ children, sub }: { children: React.ReactNode; sub?: string }) => (
    <div className="mb-2">
      <h2 className="text-[13px] font-extrabold text-[#0F172A]">{children}</h2>
      {sub && <p className="text-[10px] text-slate-500">{sub}</p>}
    </div>
  );

  // Yillik jadval: qatorlar — universitetlar, ustunlar — yillar
  const YearTable = ({ kind }: { kind: 'pubs' | 'cits' }) => (
    <table className="w-full border-collapse text-[9.5px]">
      <thead>
        <tr className="bg-slate-50">
          <th className="text-left px-1.5 py-1 font-bold text-slate-500 border-b border-slate-200">{L.colShort}</th>
          {YEARS.map((y) => (
            <th key={y} className="text-right px-1.5 py-1 font-bold text-slate-500 border-b border-slate-200">{y}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {research.map(({ u, r }, i) => {
          const ok = kind === 'pubs' ? r.pubsVerified : r.citsVerified;
          return (
            <tr key={u.id} className="border-b border-slate-100">
              <td className="px-1.5 py-[3px] font-bold" style={{ color: COLORS[i % COLORS.length] }}>{labelOf[u.id]}</td>
              {ok
                ? YEARS.map((y) => {
                    const row = r.rows.find((x) => x.year === y);
                    const v = kind === 'pubs' ? row?.publications : row?.citations;
                    return <td key={y} className="px-1.5 py-[3px] text-right font-mono text-slate-700">{typeof v === 'number' ? nf(v) : '—'}</td>;
                  })
                : <td className="px-1.5 py-[3px] text-right text-slate-400 italic" colSpan={YEARS.length}>{L.noYear}</td>}
            </tr>
          );
        })}
      </tbody>
    </table>
  );

  const MetricBar = ({ title, key_, suffix = '' }: { title: string; key_: 'oa' | 'pall' | 'c' | 'cpp'; suffix?: string }) => (
    <div className="rounded-xl border border-slate-200 p-2.5">
      <p className="text-[10px] font-bold text-[#0F172A] mb-1">{title}</p>
      <BarChart width={218} height={128} data={metricRows} margin={{ top: 18, right: 6, left: 4, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
        <XAxis dataKey="name" tick={{ fontSize: 8.5, fill: '#64748B', fontWeight: 700 }} axisLine={false} tickLine={false} interval={0} />
        <YAxis hide domain={[0, (max: number) => max * 1.18]} />
        <Bar dataKey={key_} radius={[3, 3, 0, 0]} isAnimationActive={false}>
          {metricRows.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
          <LabelList dataKey={key_} position="top" style={{ fontSize: 9, fontWeight: 700, fill: '#0F172A' }}
            formatter={(v: any) => `${key_ === 'pall' || key_ === 'c' ? nf(v) : v}${suffix}`} />
        </Bar>
      </BarChart>
    </div>
  );

  // Foydalanuvchi o'zi ochganda chop etish oynasi avtomatik chiqadi (?print=1);
  // puppeteer bilan yaratilganda bu ishlatilmaydi.
  React.useEffect(() => {
    if (typeof window === 'undefined') return;
    if (new URLSearchParams(window.location.search).get('print') !== '1') return;
    const id = window.setTimeout(() => window.print(), 900);
    return () => window.clearTimeout(id);
  }, []);

  return (
    <div style={{ background: '#fff' }} data-pdf-ready="1">
      <style>{`@page { size: A4; margin: 0 } @media print { .no-print { display: none !important } }`}</style>
      <div className="no-print" style={{ position: 'fixed', right: 16, top: 16, zIndex: 50 }}>
        <button
          onClick={() => window.print()}
          style={{ background: '#0F172A', color: '#fff', fontSize: 12, fontWeight: 700, padding: '9px 16px', borderRadius: 999, border: 'none', cursor: 'pointer', boxShadow: '0 4px 14px rgba(15,23,42,0.25)' }}
        >
          {lang === 'EN' ? 'Save as PDF' : lang === 'RU' ? 'Сохранить как PDF' : 'PDF sifatida saqlash'}
        </button>
      </div>

      {/* ───────── 1-sahifa ───────── */}
      <div style={page}>
        <div className="flex items-start justify-between border-b-2 border-[#0F172A] pb-3 mb-4">
          <div>
            <p className="text-[15px] font-black tracking-tight text-[#0F172A]">CA-IT <span className="text-[#2563EB]">RANK</span></p>
            <h1 className="text-[20px] font-extrabold text-[#0F172A] mt-1.5">{L.title}</h1>
            <p className="text-[10.5px] text-slate-500">{L.sub}</p>
          </div>
          <div className="text-right text-[9.5px] text-slate-500 leading-relaxed">
            <p className="font-bold text-slate-700">{L.cycle}</p>
            <p>{L.period}: 2021–2025</p>
          </div>
        </div>

        <H sub={`${unis.length} ${lang === 'EN' ? 'universities' : lang === 'RU' ? 'университета' : 'ta universitet'}`}>{L.selected}</H>
        <table className="w-full border-collapse text-[10px] mb-4">
          <thead>
            <tr className="bg-slate-50">
              <th className="text-left px-2 py-1.5 font-bold text-slate-500 border-b border-slate-200 w-[64px]">{L.colShort}</th>
              <th className="text-left px-2 py-1.5 font-bold text-slate-500 border-b border-slate-200">{L.colUni}</th>
              <th className="text-left px-2 py-1.5 font-bold text-slate-500 border-b border-slate-200 w-[86px]">{L.colCountry}</th>
              <th className="text-right px-2 py-1.5 font-bold text-slate-500 border-b border-slate-200 w-[54px]">{L.colRank}</th>
              <th className="text-right px-2 py-1.5 font-bold text-slate-500 border-b border-slate-200 w-[50px]">{L.colScore}</th>
              <th className="text-right px-2 py-1.5 font-bold text-slate-500 border-b border-slate-200 w-[104px]">{L.colCi}</th>
            </tr>
          </thead>
          <tbody>
            {unis.map((u, i) => (
              <tr key={u.id} className="border-b border-slate-100">
                <td className="px-2 py-1.5">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block w-2 h-2 rounded-full" style={{ background: COLORS[i % COLORS.length] }} />
                    <span className="font-black" style={{ color: COLORS[i % COLORS.length] }}>{labelOf[u.id]}</span>
                  </span>
                </td>
                <td className="px-2 py-1.5 text-[#0F172A] font-semibold leading-snug">{u.name}</td>
                <td className="px-2 py-1.5 text-slate-600">{L.names[u.countryCode] || u.country}</td>
                <td className="px-2 py-1.5 text-right font-mono text-slate-700">#{u.rank}</td>
                <td className="px-2 py-1.5 text-right font-mono font-black text-[#0F172A]">{u.total.toFixed(1)}</td>
                <td className="px-2 py-1.5 text-right font-mono text-slate-500">[{u.ci_low.toFixed(1)}–{u.ci_high.toFixed(1)}]</td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="grid grid-cols-2 gap-3 mb-4">
          <div className="rounded-xl border border-slate-200 p-3">
            <H sub={L.radarSub}>{L.radar}</H>
            <RadarChart width={320} height={248} cx={160} cy={126} outerRadius={80} data={radarData}>
              <PolarGrid stroke="#E2E8F0" />
              <PolarAngleAxis dataKey="pillar" tick={{ fill: '#64748B', fontSize: 8.5, fontWeight: 700 }} />
              <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#94A3B8', fontSize: 8 }} />
              {unis.map((u, i) => (
                <Radar key={u.id} dataKey={u.id} stroke={COLORS[i % COLORS.length]} strokeWidth={1.6}
                  fill={COLORS[i % COLORS.length]} fillOpacity={0.08} isAnimationActive={false} />
              ))}
            </RadarChart>
          </div>
          <div className="rounded-xl border border-slate-200 p-3">
            <H sub={L.barsSub}>{L.bars}</H>
            <BarChart width={320} height={248} data={barData} margin={{ top: 18, right: 4, left: -24, bottom: 0 }} barCategoryGap="18%">
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
              <XAxis dataKey="pillar" tick={{ fontSize: 9.5, fill: '#64748B', fontWeight: 800 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 8.5, fill: '#94A3B8' }} axisLine={false} tickLine={false} width={40} />
              {unis.map((u, i) => (
                <Bar key={u.id} dataKey={u.id} fill={COLORS[i % COLORS.length]} radius={[2, 2, 0, 0]} isAnimationActive={false}>
                  <LabelList dataKey={u.id} position="top" angle={-90} offset={14}
                    style={{ fontSize: 7.5, fontWeight: 700, fill: '#334155' }} />
                </Bar>
              ))}
            </BarChart>
          </div>
        </div>

        <H sub={L.pillarTableSub}>{L.pillarTable}</H>
        <table className="w-full border-collapse text-[10px]">
          <thead>
            <tr className="bg-slate-50">
              <th className="text-left px-2 py-1.5 font-bold text-slate-500 border-b border-slate-200">{lang === 'EN' ? 'Pillar' : lang === 'RU' ? 'Столп' : 'Ustun'}</th>
              <th className="text-right px-2 py-1.5 font-bold text-slate-500 border-b border-slate-200 w-[48px]">{L.colMax}</th>
              {unis.map((u, i) => (
                <th key={u.id} className="text-right px-2 py-1.5 font-black border-b border-slate-200" style={{ color: COLORS[i % COLORS.length] }}>{labelOf[u.id]}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {PILLARS.map((p, pi) => (
              <tr key={p.id} className="border-b border-slate-100">
                <td className="px-2 py-1.5 text-[#0F172A]">{['I', 'II', 'III', 'IV', 'V'][pi]}. {pname(p, lang)}</td>
                <td className="px-2 py-1.5 text-right font-mono text-slate-400">{p.nominal}</td>
                {unis.map((u) => (
                  <td key={u.id} className="px-2 py-1.5 text-right font-mono font-bold text-slate-700">{(u.praw[pi] ?? 0).toFixed(2)}</td>
                ))}
              </tr>
            ))}
            <tr className="bg-slate-50 border-t border-slate-300">
              <td className="px-2 py-1.5 font-black text-[#0F172A]">{L.total}</td>
              <td className="px-2 py-1.5 text-right font-mono text-slate-400">100</td>
              {unis.map((u, i) => (
                <td key={u.id} className="px-2 py-1.5 text-right font-mono font-black" style={{ color: COLORS[i % COLORS.length] }}>{u.totalPrecise.toFixed(2)}</td>
              ))}
            </tr>
          </tbody>
        </table>

        <Foot n={1} />
      </div>

      {/* ───────── 2-sahifa ───────── */}
      <div style={{ ...page, breakAfter: 'auto', pageBreakAfter: 'auto' }}>
        <div className="grid grid-cols-2 gap-3 mb-4">
          <div className="rounded-xl border border-slate-200 p-3">
            <H sub={L.yearTable}>{L.pubs}</H>
            <YearTable kind="pubs" />
          </div>
          <div className="rounded-xl border border-slate-200 p-3">
            <H sub={L.yearTable}>{L.cits}</H>
            <YearTable kind="cits" />
          </div>
        </div>

        <H>{L.metrics}</H>
        <div className="grid grid-cols-3 gap-3 mb-4">
          <MetricBar title={L.oa} key_="oa" suffix="%" />
          <MetricBar title={L.pall} key_="pall" />
          <MetricBar title={L.cpp} key_="cpp" />
        </div>

        <H sub={L.indSub}>{L.ind}</H>
        <table className="w-full border-collapse text-[9.5px]">
          <thead>
            <tr className="bg-slate-50">
              <th className="text-left px-1.5 py-1 font-bold text-slate-500 border-b border-slate-200 w-[18px]">#</th>
              <th className="text-left px-1.5 py-1 font-bold text-slate-500 border-b border-slate-200">{L.colInd}</th>
              <th className="text-right px-1.5 py-1 font-bold text-slate-500 border-b border-slate-200 w-[40px]">{L.colMax}</th>
              {unis.map((u, i) => (
                <th key={u.id} className="text-right px-1.5 py-1 font-black border-b border-slate-200" style={{ color: COLORS[i % COLORS.length] }}>{labelOf[u.id]}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {INDICATORS.map((ind) => (
              <tr key={ind.id} className="border-b border-slate-100">
                <td className="px-1.5 py-[3px] font-bold text-[#2563EB]">{ind.id}</td>
                <td className="px-1.5 py-[3px] text-[#0F172A] leading-snug">{iname(ind, lang)}</td>
                <td className="px-1.5 py-[3px] text-right font-mono text-slate-400">{ind.max.toFixed(1)}</td>
                {unis.map((u) => {
                  const v = (u.indicators as any)[String(ind.id)];
                  return <td key={u.id} className="px-1.5 py-[3px] text-right font-mono font-bold text-slate-700">{typeof v === 'number' ? v.toFixed(2) : '0.00'}</td>;
                })}
              </tr>
            ))}
            <tr className="bg-slate-50 border-t border-slate-300">
              <td className="px-1.5 py-1 font-black text-[#0F172A]" colSpan={2}>{L.total}</td>
              <td className="px-1.5 py-1 text-right font-mono text-slate-400">100.0</td>
              {unis.map((u, i) => (
                <td key={u.id} className="px-1.5 py-1 text-right font-mono font-black" style={{ color: COLORS[i % COLORS.length] }}>{u.totalPrecise.toFixed(2)}</td>
              ))}
            </tr>
          </tbody>
        </table>

        <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3">
          <p className="text-[11px] font-extrabold text-[#0F172A] mb-1">{L.method}</p>
          <p className="text-[9.5px] text-slate-600 leading-relaxed">{L.methodText}</p>
        </div>

        <Foot n={2} />
      </div>
    </div>
  );
};
