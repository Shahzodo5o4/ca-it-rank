import React from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis } from 'recharts';
import { uniFact, fmtFact, sourceLabel, type Fact } from '../data/facts';
import { University, UNIVERSITIES, PILLARS, INDICATORS, META } from '../data/rankdata';
import { researchByYear, localLogo } from '../data/research';
import { CA_MAP, projectLonLat, COUNTRY_AGG, REGION_AGG } from '../data/analytics';
import { uniLocation } from '../data/addresses';

// ─────────────────────────────────────────────────────────────────────────────
// CA-IT Rank — universitet PDF hisoboti (A4, 2 sahifa).
// QOIDA: hisobotda faqat ma'lumotlar bazasida mavjud qiymatlar ko'rsatiladi.
// Qiymat yo'q bo'lsa — "Kiritilmagan" deb aniq yoziladi, hech qachon taxminiy
// yoki standart (to'qima) qiymat qo'yilmaydi.
// ─────────────────────────────────────────────────────────────────────────────

type PdfLang = 'UZ' | 'EN' | 'RU';

const PILLAR_COLORS = ['#1E3A8A', '#0D9488', '#7C3AED', '#D97706', '#0891B2'];
const PAGE_W = 794;
const PAGE_H = 1123;

// Saytning ommaviy manzili. Build paytida VITE_SITE_URL berilsa, QR kod
// universitet profiliga olib boradi; berilmasa QR kod chiqarilmaydi.
const SITE_URL: string = ((import.meta as any).env?.VITE_SITE_URL || '').replace(/\/$/, '');

const TXT = {
  UZ: {
    reportTitle: 'Universitet hisoboti',
    cycle: META.labelUz,
    period: 'Nashrlar davri',
    totalScore: 'Umumiy ball',
    outOf: '100 dan',
    ci: '95% ishonch oralig\'i',
    regionRank: 'Mintaqadagi o\'rni',
    countryRank: 'Davlatdagi o\'rni',
    links: 'Havolalar',
    rorLink: 'ROR reyestri',
    oaLink: 'OpenAlex profili',
    webLink: 'Rasmiy sayt',
    citsByYear: 'Iqtiboslar',
    citsDiff: (n: number) => `Yillik iqtiboslar yig\'indisi jami C dan ${Math.abs(n)} taga farq qiladi — OpenAlex yozuvlari turli kunlarda olingan.`,
    citsNote: 'Iqtiboslar — shu yili chop etilgan IT nashrlarga hozirgacha kelgan iqtiboslar (o\'z-o\'zini iqtibos qilish chiqarilgan).',
    citsUnverified: 'Yillik iqtibos taqsimoti tekshiruvdan o\'tmagan — faqat jami qiymat ko\'rsatildi.',
    locTitle: 'Joylashuv',
    countryLbl: 'Mamlakat',
    coords: 'Koordinatalar',
    approx: 'Taxminiy koordinata',
    addrSource: 'Manba',
    address: 'Aniq manzil',
    addressMissing: 'Kiritilmagan (universitet tasdiqlagan manzil keyinroq qo\'shiladi)',
    cpp: 'Bir maqolaga iqtibos',
    cppCmp: (c: string, cv: string, r: string) => `${c}: ${cv} · Mintaqa: ${r}`,
    facts: 'Asosiy ma\'lumotlar',
    city: 'Shahar',
    founded: 'Tashkil etilgan',
    students: 'Talabalar',
    faculty: 'Professor-o\'qituvchilar',
    country: 'Davlat',
    notEntered: 'Kiritilmagan',
    pillarsTitle: '5 ta ustun bo\'yicha natija',
    pillarsSub: 'Har bir ustunda olingan ball va maksimalga nisbatan foizi',
    thisUni: 'Universitet',
    regionAvg: 'Mintaqa o\'rtachasi',
    countryAvg: 'Davlat o\'rtachasi',
    avgNote: 'Foizlar ustun maksimaliga nisbatan hisoblangan; chiziqchalar mintaqa va davlat o\'rtachasini ko\'rsatadi.',
    itProgs: 'IT bakalavr dasturlari',
    notFound: 'Ochiq manbada topilmadi',
    factsNote: 'Ball hisobiga kirmaydi; manbasi ko\'rsatilgan.',
    points: 'ball',
    indicatorsTitle: 'Indikatorlar bo\'yicha ballar',
    indicatorsSub: '13 ta faol indikator — olingan ball va maksimal ball',
    colNo: '№',
    colIndicator: 'Indikator',
    colMax: 'Maks.',
    colScore: 'Ball',
    colShare: 'Bajarilish',
    pillarTotal: 'Ustun jami',
    researchTitle: 'IT tadqiqot ko\'rsatkichlari (2021–2025)',
    pubs: 'IT nashrlar (PALL)',
    cits: 'Iqtiboslar (C)',
    oa: 'Ochiq kirish ulushi',
    year: 'Yil',
    pubsByYear: 'IT nashrlar',
    noHistory: 'Yillik ma\'lumot mavjud emas',
    methodTitle: 'Hisoblash usuli va manbalar',
    methodText:
      'Barcha qiymatlar ochiq manbalardan avtomatik olingan (OpenAlex, ROR, SCImago, Retraction Watch, ICPC, CTFtime, tashqi tarmoq skanerlari). ' +
      'Indikator balli I = min(Bm·K/Kref, Bm) formulasi bilan hisoblanadi; Kref — mintaqadagi 95-protsentil. ' +
      'Ishonch oralig\'i 1000 iteratsiyali Monte-Karlo simulyatsiyasi bilan baholangan.',
    generated: 'Hisobot yaratilgan sana',
    license: 'Ma\'lumotlar CC BY 4.0 litsenziyasi ostida',
    page: 'Sahifa',
    scan: 'Onlayn profil',
    months: ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentyabr', 'oktyabr', 'noyabr', 'dekabr'],
  },
  EN: {
    reportTitle: 'University report',
    cycle: META.labelEn,
    period: 'Publication period',
    totalScore: 'Total score',
    outOf: 'out of 100',
    ci: '95% confidence interval',
    regionRank: 'Regional rank',
    countryRank: 'National rank',
    links: 'Links',
    rorLink: 'ROR registry',
    oaLink: 'OpenAlex profile',
    webLink: 'Official website',
    citsByYear: 'Citations',
    citsDiff: (n: number) => `Yearly citations sum differs from total C by ${Math.abs(n)} — OpenAlex records were retrieved on different days.`,
    citsNote: 'Citations — citations received to date by IT papers published in that year (self-citations excluded).',
    citsUnverified: 'Yearly citation split could not be verified — only the total is shown.',
    locTitle: 'Location',
    countryLbl: 'Country',
    coords: 'Coordinates',
    approx: 'Approximate coordinates',
    addrSource: 'Source',
    address: 'Street address',
    addressMissing: 'Not provided (the address confirmed by the university will be added later)',
    cpp: 'Citations per paper',
    cppCmp: (c: string, cv: string, r: string) => `${c}: ${cv} · Region: ${r}`,
    facts: 'Key facts',
    city: 'City',
    founded: 'Founded',
    students: 'Students',
    faculty: 'Academic staff',
    country: 'Country',
    notEntered: 'Not provided',
    pillarsTitle: 'Results across the 5 pillars',
    pillarsSub: 'Points earned in each pillar and share of the pillar maximum',
    thisUni: 'University',
    regionAvg: 'Regional average',
    countryAvg: 'National average',
    avgNote: 'Percentages are relative to the pillar maximum; the tick marks show the regional and national averages.',
    itProgs: 'IT bachelor programmes',
    notFound: 'Not found in open sources',
    factsNote: 'Not used in scoring; source shown.',
    points: 'pts',
    indicatorsTitle: 'Indicator scores',
    indicatorsSub: '13 active indicators — score earned and maximum score',
    colNo: '#',
    colIndicator: 'Indicator',
    colMax: 'Max',
    colScore: 'Score',
    colShare: 'Attainment',
    pillarTotal: 'Pillar total',
    researchTitle: 'IT research output (2021–2025)',
    pubs: 'IT publications (PALL)',
    cits: 'Citations (C)',
    oa: 'Open access share',
    year: 'Year',
    pubsByYear: 'IT publications',
    noHistory: 'No yearly data available',
    methodTitle: 'Method and sources',
    methodText:
      'All values are collected automatically from open sources (OpenAlex, ROR, SCImago, Retraction Watch, ICPC, CTFtime, external network scanners). ' +
      'Each indicator score is I = min(Bm·K/Kref, Bm), where Kref is the regional 95th percentile. ' +
      'The confidence interval is estimated with a 1,000-iteration Monte Carlo simulation.',
    generated: 'Report generated on',
    license: 'Data released under CC BY 4.0',
    page: 'Page',
    scan: 'Online profile',
    months: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
  },
  RU: {
    reportTitle: 'Отчёт университета',
    cycle: 'Нулевой цикл (технический тест)',
    period: 'Период публикаций',
    totalScore: 'Общий балл',
    outOf: 'из 100',
    ci: '95% доверительный интервал',
    regionRank: 'Место в регионе',
    countryRank: 'Место в стране',
    links: 'Ссылки',
    rorLink: 'Реестр ROR',
    oaLink: 'Профиль OpenAlex',
    webLink: 'Официальный сайт',
    citsByYear: 'Цитирования',
    citsDiff: (n: number) => `Сумма по годам отличается от итога C на ${Math.abs(n)} — записи OpenAlex получены в разные дни.`,
    citsNote: 'Цитирования — цитирования, полученные на сегодня IT-публикациями данного года (без самоцитирования).',
    citsUnverified: 'Годовое распределение цитирований не прошло проверку — показан только итог.',
    locTitle: 'Расположение',
    countryLbl: 'Страна',
    coords: 'Координаты',
    approx: 'Приблизительные координаты',
    addrSource: 'Источник',
    address: 'Точный адрес',
    addressMissing: 'Не указан (адрес, подтверждённый университетом, будет добавлен позже)',
    cpp: 'Цитирований на статью',
    cppCmp: (c: string, cv: string, r: string) => `${c}: ${cv} · Регион: ${r}`,
    facts: 'Основные сведения',
    city: 'Город',
    founded: 'Основан',
    students: 'Студенты',
    faculty: 'Преподаватели',
    country: 'Страна',
    notEntered: 'Не указано',
    pillarsTitle: 'Результаты по 5 направлениям',
    pillarsSub: 'Баллы по каждому направлению и доля от максимума',
    thisUni: 'Университет',
    regionAvg: 'Среднее по региону',
    countryAvg: 'Среднее по стране',
    avgNote: 'Проценты рассчитаны от максимума столпа; метки показывают среднее по региону и по стране.',
    itProgs: 'IT-программы (бак.)',
    notFound: 'Нет в открытых источниках',
    factsNote: 'Не входит в расчёт баллов; указан источник.',
    points: 'б.',
    indicatorsTitle: 'Баллы по индикаторам',
    indicatorsSub: '13 активных индикаторов — полученный и максимальный балл',
    colNo: '№',
    colIndicator: 'Индикатор',
    colMax: 'Макс.',
    colScore: 'Балл',
    colShare: 'Выполнение',
    pillarTotal: 'Итого по направлению',
    researchTitle: 'IT-исследования (2021–2025)',
    pubs: 'IT-публикации (PALL)',
    cits: 'Цитирования (C)',
    oa: 'Доля открытого доступа',
    year: 'Год',
    pubsByYear: 'IT-публикации',
    noHistory: 'Годовые данные отсутствуют',
    methodTitle: 'Методика и источники',
    methodText:
      'Все значения автоматически получены из открытых источников (OpenAlex, ROR, SCImago, Retraction Watch, ICPC, CTFtime, внешние сетевые сканеры). ' +
      'Балл индикатора: I = min(Bm·K/Kref, Bm), где Kref — 95-й перцентиль по региону. ' +
      'Доверительный интервал оценён методом Монте-Карло (1000 итераций).',
    generated: 'Дата формирования отчёта',
    license: 'Данные распространяются по лицензии CC BY 4.0',
    page: 'Страница',
    scan: 'Онлайн-профиль',
    months: ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'],
  },
} as const;

const COUNTRY_NAMES: Record<string, Record<PdfLang, string>> = {
  UZ: { UZ: "O'zbekiston", EN: 'Uzbekistan', RU: 'Узбекистан' },
  KZ: { UZ: "Qozog'iston", EN: 'Kazakhstan', RU: 'Казахстан' },
  KG: { UZ: "Qirg'iziston", EN: 'Kyrgyzstan', RU: 'Кыргызстан' },
  TJ: { UZ: 'Tojikiston', EN: 'Tajikistan', RU: 'Таджикистан' },
  TM: { UZ: 'Turkmaniston', EN: 'Turkmenistan', RU: 'Туркменистан' },
};

const hasValue = (v: unknown) => v !== null && v !== undefined && v !== '' && !(typeof v === 'number' && isNaN(v));

// Radar o'qi yorlig'i — uzun nomlarni ikki qatorga bo'ladi, chetda kesilmasin.
const RadarTick = (props: any) => {
  const { x, y, payload, textAnchor } = props;
  const words = String(payload.value).split(' ');
  const mid = Math.ceil(words.length / 2);
  const lines = words.length > 1 ? [words.slice(0, mid).join(' '), words.slice(mid).join(' ')] : [String(payload.value)];
  const dy = y < 140 ? -4 - (lines.length - 1) * 11 : y > 160 ? 6 : -((lines.length - 1) * 11) / 2;
  return (
    <text x={x} y={y + dy} textAnchor={textAnchor} fill="#475569" fontSize={9} fontWeight={600}>
      {lines.map((l, i) => (
        <tspan key={i} x={x} dy={i === 0 ? 0 : 11}>{l}</tspan>
      ))}
    </text>
  );
};

const fmtInt = (n: number) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');

function formatDate(d: Date, lang: PdfLang) {
  const m = TXT[lang].months[d.getMonth()];
  if (lang === 'EN') return `${m} ${d.getDate()}, ${d.getFullYear()}`;
  if (lang === 'RU') return `${d.getDate()} ${m} ${d.getFullYear()} г.`;
  return `${d.getFullYear()}-yil ${d.getDate()}-${m}`;
}

interface ReportPdfProps {
  uni: University;
  lang: string;
  /** Eski chaqiruvlar bilan moslik uchun; hisobot o'z ma'lumotidan foydalanadi. */
  t?: any;
  regionAvg?: number[];
}

export const ReportPdf: React.FC<ReportPdfProps> = ({ uni, lang: rawLang }) => {
  const lang: PdfLang = rawLang === 'EN' || rawLang === 'RU' ? rawLang : 'UZ';
  const L = TXT[lang];
  const nameOf = (o: any) => (lang === 'EN' ? o.name_en : lang === 'RU' ? o.name_ru : o.name_uz);

  // Mintaqa o'rtachasi — reytingdagi barcha universitetlar bo'yicha (0–100 %)
  const regionAvg = PILLARS.map((_, i) => UNIVERSITIES.reduce((s, u) => s + (u.p[i] || 0), 0) / UNIVERSITIES.length);

  const countryUnis = UNIVERSITIES.filter((u) => u.countryCode === uni.countryCode).sort((a, b) => b.totalPrecise - a.totalPrecise);
  const countryRank = countryUnis.findIndex((u) => u.id === uni.id) + 1;
  // Davlat o'rtachasi — shu davlatdagi universitetlar bo'yicha (0–100 %)
  const countryAvg = PILLARS.map((_, i) => countryUnis.reduce((s, u) => s + (u.p[i] || 0), 0) / (countryUnis.length || 1));

  const radarData = PILLARS.map((p, i) => ({
    pillar: nameOf(p),
    value: uni.p[i] || 0,
    compare: Number(regionAvg[i].toFixed(1)),
    country: Number(countryAvg[i].toFixed(1)),
  }));

  // Talabalar/professor-o'qituvchilar soni Nizomning 19-bandi (Zero-API) bo'yicha
  // umuman yig'ilmaydi, shuning uchun bo'sh katak sifatida ko'rsatilmaydi.
  // Talabalar va PO' — ball hisobiga kirmaydi, faqat manbasi bor qiymat (data/uni_facts.csv).
  const fStu = uniFact(uni.id, 'students');
  const fStaff = uniFact(uni.id, 'academic_staff');
  const fIt = uniFact(uni.id, 'it_programs');
  const src = (f: Fact | null) => (f ? `${f.year ? f.year + ' · ' : ''}${sourceLabel(f.sourceType, lang as any)}` : undefined);
  const facts: { label: string; value: string | null; note?: string }[] = [
    { label: L.city, value: hasValue(uni.city) ? String(uni.city) : null },
    { label: L.founded, value: hasValue(uni.founded) ? String(uni.founded) : null },
    { label: L.students, value: fStu ? fmtFact(fStu) : null, note: src(fStu) },
    { label: L.faculty, value: fStaff ? fmtFact(fStaff) : null, note: src(fStaff) },
    { label: L.itProgs, value: fIt ? fmtFact(fIt) : null, note: src(fIt) },
  ];

  const m = uni.metrics || ({} as University['metrics']);
  const pall = hasValue(m.PALL) ? m.PALL : null;
  const cits = hasValue(m.C) ? m.C : null;
  const oaShare = pall && hasValue(m.P_OA) ? (m.P_OA / pall) * 100 : null;
  const cpp = pall && cits !== null ? cits / pall : null;
  const countryCpp = COUNTRY_AGG.find((c) => c.key === uni.countryCode)?.cpp ?? null;

  // Joylashuv — faqat mavjud koordinatalar; bir nechta OTM bir nuqtada bo'lsa — shahar markazi (taxminiy)
  const loc = uniLocation(uni.id);
  const lat = loc.lat;
  const lng = loc.lng;
  const hasLoc = lat !== null && lng !== null;
  const approxLoc = hasLoc && loc.approx;
  const address = lang === 'EN' ? (loc.addressEn || loc.addressLocal) : (loc.addressLocal || loc.addressEn);
  const fmtCoord = (v: number, pos: string, neg: string) => `${Math.abs(v).toFixed(4)}° ${v >= 0 ? pos : neg}`;
  const marker = hasLoc ? projectLonLat(lng as number, lat as number) : null;

  // Yillik qiymatlar — faqat tekshiruvdan o'tganlari (yig'indi PALL / C ga teng)
  const research = researchByYear(uni.id);
  const history = research.rows;
  const maxPub = Math.max(1, ...history.map((h) => h.publications || 0));
  const maxCit = Math.max(1, ...history.map((h) => h.citations || 0));
  const logo = localLogo(uni.id);
  const links = [
    { label: L.rorLink, href: `https://ror.org/${uni.id}`, text: `ror.org/${uni.id}` },
    ...(uni.openalex ? [{ label: L.oaLink, href: `https://openalex.org/${uni.openalex}`, text: `openalex.org/${uni.openalex}` }] : []),
    ...(uni.domain ? [{ label: L.webLink, href: `https://${uni.domain}`, text: uni.domain }] : []),
  ];

  const countryName = COUNTRY_NAMES[uni.countryCode]?.[lang] || uni.country;
  const today = formatDate(new Date(), lang);
  const profileUrl = SITE_URL ? `${SITE_URL}/?uni=${uni.id}` : '';

  const page: React.CSSProperties = {
    width: PAGE_W,
    height: PAGE_H,
    padding: '44px 48px 36px',
    boxSizing: 'border-box',
    display: 'flex',
    flexDirection: 'column',
    background: '#fff',
    overflow: 'hidden',
    breakAfter: 'page',
    pageBreakAfter: 'always',
    position: 'relative',
  };

  const PageFooter = ({ n }: { n: number }) => (
    <div className="mt-auto pt-4 border-t border-slate-200 flex justify-between items-center text-[10px] text-slate-400">
      <span>
        <b className="text-slate-500">CA-IT RANK</b> · {uni.name} · ROR {uni.id}
      </span>
      <span>
        {L.page} {n} / 2
      </span>
    </div>
  );

  return (
    <div id={`pdf-report-${uni.id}`} data-pdf-ready="1" style={{ width: PAGE_W, margin: '0 auto', background: '#fff' }}>
      <style>{`@page { size: A4; margin: 0; } html, body { margin: 0; padding: 0; background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; }`}</style>

      {/* ═══════════════ 1-SAHIFA ═══════════════ */}
      <section style={page}>
        {/* Brend satri */}
        <div className="flex justify-between items-center pb-3 mb-4 border-b-2 border-[#1E3A8A]">
          <div className="flex items-baseline gap-2">
            <span className="font-extrabold text-[17px] text-[#0F172A]">
              CA-IT <span className="text-[#2563EB]">RANK</span>
            </span>
            <span className="text-[11px] font-semibold text-slate-500">{L.reportTitle}</span>
          </div>
          <div className="text-right text-[10px] text-slate-500 leading-tight">
            <div className="font-bold text-slate-600">{L.cycle}</div>
            <div>
              {L.period}: {META.pubPeriod}
            </div>
          </div>
        </div>

        {/* Universitet va ball */}
        <div className="flex justify-between items-start gap-6 mb-4">
          <div className="shrink-0 w-[76px] h-[76px] rounded-2xl border border-slate-200 bg-white flex items-center justify-center overflow-hidden">
            {logo ? (
              <img src={logo} alt="" style={{ width: 56, height: 56, objectFit: 'contain' }} />
            ) : (
              <span className="text-[15px] font-black text-[#1E3A8A] text-center leading-tight px-1">{(uni.short || uni.countryCode).slice(0, 6)}</span>
            )}
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-2">
              <span className="text-[10px] font-black tracking-widest text-[#1E3A8A] bg-[#EFF6FF] border border-[#BFDBFE] rounded px-1.5 py-0.5">
                {uni.countryCode}
              </span>
              <span className="text-[11px] font-semibold text-slate-500">{countryName}</span>
            </div>
            <h1 className="text-[26px] font-black text-[#0F172A] leading-tight">{uni.name}</h1>
            <div className="flex flex-wrap gap-x-4 gap-y-1 mt-3 text-[11px] text-slate-500 font-medium">
              {uni.short && <span className="font-bold text-slate-700">{uni.short}</span>}
              <span>ROR: {uni.id}</span>
              {uni.openalex && <span>OpenAlex: {uni.openalex}</span>}
            </div>
          </div>
          <div className="shrink-0 w-[170px] rounded-2xl bg-[#0F172A] text-white p-4 text-center">
            <div className="text-[10px] uppercase tracking-widest text-slate-400 font-bold">{L.totalScore}</div>
            <div className="text-[44px] font-black leading-none mt-1">{uni.total.toFixed(1)}</div>
            <div className="text-[10px] text-slate-400 mt-1">{L.outOf}</div>
            <div className="text-[10px] text-slate-300 mt-2 pt-2 border-t border-slate-700">
              {L.ci}:<br />
              <span className="whitespace-nowrap font-bold text-white">[{uni.ci_low.toFixed(1)} – {uni.ci_high.toFixed(1)}]</span>
            </div>
          </div>
        </div>

        {/* O'rinlar */}
        <div className="grid grid-cols-2 gap-3 mb-4">
          {[
            { label: L.regionRank, value: `#${uni.rank}`, sub: `/ ${UNIVERSITIES.length}` },
            { label: L.countryRank, value: `#${countryRank}`, sub: `/ ${countryUnis.length}` },
          ].map((r) => (
            <div key={r.label} className="rounded-xl border border-slate-200 px-4 py-3">
              <div className="text-[10px] uppercase tracking-wider text-slate-400 font-bold">{r.label}</div>
              <div className="text-[22px] font-black text-[#0F172A] leading-tight">
                {r.value} <span className="text-[12px] font-semibold text-slate-400">{r.sub}</span>
              </div>
            </div>
          ))}
        </div>

        {/* Havolalar */}
        <div className="mb-4 flex items-center gap-1.5 flex-nowrap whitespace-nowrap text-[9.5px]">
          <span className="text-[10px] uppercase tracking-wider text-slate-400 font-bold mr-1">{L.links}:</span>
          {links.map((l) => (
            <a key={l.href} href={l.href} className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2 py-1" style={{ textDecoration: 'none' }}>
              <span className="font-bold text-slate-600">{l.label}</span>
              <span className="text-[#2563EB]">{l.text}</span>
            </a>
          ))}
        </div>

        {/* Asosiy ma'lumotlar */}
        <div className="mb-4">
          <div className="flex items-baseline justify-between gap-3 mb-2">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{L.facts}</div>
            <div className="text-[8.5px] text-slate-400">{L.factsNote}</div>
          </div>
          <div className="grid grid-cols-5 rounded-xl bg-slate-50 border border-slate-100">
            {facts.map((f, i) => (
              <div key={f.label} className={`px-4 py-3 ${i > 0 ? 'border-l border-slate-200' : ''}`}>
                <div className="text-[10px] uppercase tracking-wider text-slate-400 font-bold">{f.label}</div>
                {f.value ? (
                  <>
                    <div className="text-[13px] font-bold text-[#0F172A] mt-0.5">{f.value}</div>
                    {f.note && <div className="text-[8.5px] text-slate-400 mt-0.5 leading-tight">{f.note}</div>}
                  </>
                ) : (
                  <div className="text-[10.5px] italic text-slate-400 mt-0.5 leading-tight">{L.notFound}</div>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Ustunlar */}
        <div>
          <h2 className="text-[16px] font-extrabold text-[#0F172A]">{L.pillarsTitle}</h2>
          <p className="text-[11px] text-slate-500 mb-3">{L.pillarsSub}</p>
          <div className="flex items-center gap-4">
            <div style={{ width: 330, height: 262 }} className="shrink-0">
              <RadarChart width={330} height={232} cx={165} cy={117} outerRadius={78} data={radarData}>
                <PolarGrid stroke="#E2E8F0" />
                <PolarAngleAxis dataKey="pillar" tick={<RadarTick />} />
                <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
                <Radar dataKey="compare" stroke="#94A3B8" strokeDasharray="4 3" fill="#94A3B8" fillOpacity={0.08} isAnimationActive={false} />
                <Radar dataKey="country" stroke="#D97706" strokeDasharray="2 2" fill="#D97706" fillOpacity={0.05} isAnimationActive={false} />
                <Radar dataKey="value" stroke="#2563EB" strokeWidth={2} fill="#2563EB" fillOpacity={0.2} isAnimationActive={false} />
              </RadarChart>
              <div className="flex flex-wrap justify-center gap-x-3 gap-y-0.5 text-[9.5px] text-slate-500 -mt-1">
                <span className="flex items-center gap-1">
                  <span className="inline-block w-3 h-[3px] bg-[#2563EB]" /> {uni.short || L.thisUni}
                </span>
                <span className="flex items-center gap-1">
                  <span className="inline-block w-3 h-0 border-t-2 border-dashed border-[#94A3B8]" /> {L.regionAvg} ({UNIVERSITIES.length})
                </span>
                <span className="flex items-center gap-1">
                  <span className="inline-block w-3 h-0 border-t-2 border-dotted border-[#D97706]" /> {L.countryAvg} ({countryUnis.length})
                </span>
              </div>
            </div>
            <div className="flex-1 flex flex-col gap-2">
              {PILLARS.map((p, i) => {
                const pct = Math.max(0, Math.min(100, uni.p[i] || 0));
                return (
                  <div key={p.id}>
                    <div className="flex justify-between items-baseline text-[11px] mb-1">
                      <span className="font-bold" style={{ color: PILLAR_COLORS[i] }}>
                        {p.id}. {nameOf(p)}
                      </span>
                      <span className="font-bold text-[#0F172A]">
                        {(uni.praw[i] || 0).toFixed(1)} / {p.nominal} {L.points}
                        <span className="text-slate-400 font-semibold"> · {pct.toFixed(0)}%</span>
                      </span>
                    </div>
                    <div className="flex justify-end gap-3 text-[8.5px] text-slate-400 mb-0.5">
                      <span><span className="inline-block w-[2px] h-2 bg-slate-500 align-middle mr-1" />{L.regionAvg}: <b className="text-slate-600">{regionAvg[i].toFixed(0)}%</b></span>
                      <span><span className="inline-block w-[2px] h-2 bg-[#D97706] align-middle mr-1" />{L.countryAvg} ({uni.countryCode}): <b className="text-slate-600">{countryAvg[i].toFixed(0)}%</b></span>
                    </div>
                    <div className="relative h-2.5 w-full bg-slate-100 rounded-full overflow-hidden">
                      <div className="h-full rounded-full" style={{ width: `${pct}%`, backgroundColor: PILLAR_COLORS[i] }} />
                      <div
                        className="absolute top-0 bottom-0 w-[2px] bg-slate-500"
                        style={{ left: `calc(${Math.min(100, regionAvg[i])}% - 1px)` }}
                        title={L.regionAvg}
                      />
                      <div
                        className="absolute top-0 bottom-0 w-[2px] bg-[#D97706]"
                        style={{ left: `calc(${Math.min(100, countryAvg[i])}% - 1px)` }}
                        title={L.countryAvg}
                      />
                    </div>
                  </div>
                );
              })}
              <div className="text-[9px] text-slate-400">{L.avgNote}</div>
            </div>
          </div>
        </div>

        {/* Joylashuv */}
        <div className="mt-3 rounded-xl border border-slate-200 px-4 py-3 flex gap-5 items-center">
          <svg viewBox={`0 0 ${CA_MAP.width} ${CA_MAP.height}`} width={190} height={Math.round(190 * CA_MAP.height / CA_MAP.width)} className="shrink-0 rounded-lg bg-[#F8FAFC]">
            {CA_MAP.countries.map((c) => (
              <path key={c.id} d={c.d}
                fill={c.code === uni.countryCode ? '#BFDBFE' : c.code ? '#E2E8F0' : '#F8FAFC'}
                stroke={c.code === uni.countryCode ? '#2563EB' : '#CBD5E1'}
                strokeWidth={c.code === uni.countryCode ? 1.6 : 0.8} />
            ))}
            {marker && (
              <g>
                <circle cx={marker[0]} cy={marker[1]} r={14} fill="#2563EB" fillOpacity={0.18} />
                <circle cx={marker[0]} cy={marker[1]} r={6} fill="#2563EB" stroke="#fff" strokeWidth={2.5} />
              </g>
            )}
          </svg>
          <div className="flex-1 min-w-0">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-2">{L.locTitle}</div>
            <div className="grid grid-cols-2 gap-x-4 gap-y-2.5">
              <div>
                <div className="text-[9px] uppercase tracking-wider text-slate-400 font-bold">{L.city}</div>
                {hasValue(uni.city) ? <div className="text-[12px] font-bold text-[#0F172A]">{uni.city}</div> : <div className="text-[11px] italic text-slate-400">{L.notEntered}</div>}
              </div>
              <div>
                <div className="text-[9px] uppercase tracking-wider text-slate-400 font-bold">{L.countryLbl}</div>
                <div className="text-[12px] font-bold text-[#0F172A]">{countryName}</div>
              </div>
              <div className="col-span-2">
                <div className="text-[9px] uppercase tracking-wider text-slate-400 font-bold">{L.coords}</div>
                {hasLoc ? (
                  <div className="text-[12px] font-bold text-[#0F172A] font-mono">
                    {fmtCoord(lat as number, 'N', 'S')}, {fmtCoord(lng as number, 'E', 'W')}
                    {approxLoc && <span className="ml-2 font-sans text-[10px] font-semibold text-amber-700">({L.approx})</span>}
                  </div>
                ) : <div className="text-[11px] italic text-slate-400">{L.notEntered}</div>}
              </div>
              <div className="col-span-2">
                <div className="text-[9px] uppercase tracking-wider text-slate-400 font-bold">{L.address}</div>
                {address ? (
                  <div className="text-[11px] font-semibold text-[#0F172A] leading-snug">
                    {address}
                    {loc.sourceUrl && <div className="text-[9px] font-normal text-slate-400 mt-0.5">{L.addrSource}: {loc.sourceUrl.replace(/^https?:\/\//, '').replace(/\/$/, '')}</div>}
                  </div>
                ) : <div className="text-[11px] italic text-slate-400">{L.addressMissing}</div>}
              </div>
            </div>
          </div>
        </div>

        <PageFooter n={1} />
      </section>

      {/* ═══════════════ 2-SAHIFA ═══════════════ */}
      <section style={page}>
        <h2 className="text-[16px] font-extrabold text-[#0F172A]">{L.indicatorsTitle}</h2>
        <p className="text-[11px] text-slate-500 mb-3">{L.indicatorsSub}</p>

        <table className="w-full border-collapse text-[10.5px]">
          <thead>
            <tr className="border-b-2 border-slate-800 text-[9px] uppercase tracking-wider text-slate-500">
              <th className="py-1.5 text-left w-7">{L.colNo}</th>
              <th className="py-1.5 text-left">{L.colIndicator}</th>
              <th className="py-1.5 text-right w-12">{L.colMax}</th>
              <th className="py-1.5 text-right w-12">{L.colScore}</th>
              <th className="py-1.5 text-left pl-4 w-[150px]">{L.colShare}</th>
            </tr>
          </thead>
          <tbody>
            {PILLARS.map((p, pi) => {
              const inds = INDICATORS.filter((ind) => ind.pillar === p.id);
              return (
                <React.Fragment key={p.id}>
                  <tr style={{ backgroundColor: `${PILLAR_COLORS[pi]}10` }}>
                    <td colSpan={3} className="py-1.5 px-1 font-extrabold text-[10px]" style={{ color: PILLAR_COLORS[pi] }}>
                      {p.id}. {nameOf(p)}
                    </td>
                    <td className="py-1.5 text-right font-extrabold text-[10px]" style={{ color: PILLAR_COLORS[pi] }}>
                      {(uni.praw[pi] || 0).toFixed(1)}
                    </td>
                    <td className="py-1.5 pl-4 text-[9px] text-slate-500">
                      {L.pillarTotal}: {p.nominal}
                    </td>
                  </tr>
                  {inds.map((ind) => {
                    const raw = uni.indicators?.[String(ind.id)];
                    const has = hasValue(raw);
                    const score = has ? (raw as number) : null;
                    const share = score !== null && ind.max > 0 ? Math.max(0, Math.min(100, (score / ind.max) * 100)) : 0;
                    return (
                      <tr key={ind.id} className="border-b border-slate-100">
                        <td className="py-1.5 font-bold text-slate-400">{ind.id}</td>
                        <td className="py-1.5 pr-2 font-semibold text-[#0F172A] leading-snug">{nameOf(ind)}</td>
                        <td className="py-1.5 text-right text-slate-500">{ind.max.toFixed(1)}</td>
                        <td className="py-1.5 text-right font-extrabold text-[#0F172A]">
                          {score !== null ? score.toFixed(2) : <span className="italic font-normal text-slate-400">{L.notEntered}</span>}
                        </td>
                        <td className="py-1.5 pl-4">
                          <div className="flex items-center gap-2">
                            <div className="h-1.5 flex-1 bg-slate-100 rounded-full overflow-hidden">
                              <div className="h-full rounded-full" style={{ width: `${share}%`, backgroundColor: PILLAR_COLORS[pi] }} />
                            </div>
                            <span className="w-8 text-right text-[9px] text-slate-500">{score !== null ? `${share.toFixed(0)}%` : '—'}</span>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>

        {/* Tadqiqot ko'rsatkichlari */}
        <div className="mt-5 rounded-xl border border-slate-200 p-4">
          <h3 className="text-[12px] font-extrabold text-[#0F172A] mb-3">{L.researchTitle}</h3>
          <div className="flex gap-5">
            <div className="w-[190px] shrink-0 flex flex-col gap-2.5">
              {[
                { label: L.pubs, value: pall !== null ? fmtInt(pall) : null },
                { label: L.cits, value: cits !== null ? fmtInt(cits) : null },
                { label: L.oa, value: oaShare !== null ? `${oaShare.toFixed(1)}%` : null },
                { label: L.cpp, value: cpp !== null ? cpp.toFixed(2) : null,
                  sub: L.cppCmp(uni.countryCode, countryCpp !== null ? countryCpp.toFixed(2) : '—', REGION_AGG.cpp !== null ? REGION_AGG.cpp.toFixed(2) : '—') },
              ].map((k: { label: string; value: string | null; sub?: string }) => (
                <div key={k.label} className="rounded-lg bg-slate-50 px-3 py-2">
                  <div className="text-[9px] uppercase tracking-wider font-bold text-slate-400">{k.label}</div>
                  {k.value ? (
                    <div className="text-[17px] font-black text-[#0F172A] leading-tight">{k.value}{k.sub && <div className="text-[9px] font-semibold text-slate-400 mt-0.5">{k.sub}</div>}</div>
                  ) : (
                    <div className="text-[11px] italic text-slate-400">{L.notEntered}</div>
                  )}
                </div>
              ))}
            </div>
            <div className="flex-1">
              {history.length === 0 ? (
                <div className="h-full flex items-center justify-center text-[11px] italic text-slate-400">{L.noHistory}</div>
              ) : (
                <>
                  <table className="w-full text-[10px] border-collapse">
                    <thead>
                      <tr className="text-[9px] uppercase tracking-wider text-slate-400 border-b border-slate-200">
                        <th className="py-1 text-left w-10">{L.year}</th>
                        <th className="py-1 text-left">{L.pubsByYear}</th>
                        <th className="py-1 text-left">{L.citsByYear}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {history.map((h) => (
                        <tr key={h.year} className="border-b border-slate-100">
                          <td className="py-1.5 font-bold text-slate-600">{h.year}</td>
                          <td className="py-1.5">
                            {h.publications === null ? <span className="text-slate-400">—</span> : (
                              <div className="flex items-center gap-2">
                                <div className="h-2 bg-[#0D9488] rounded-sm" style={{ width: `${(h.publications / maxPub) * 100}px`, minWidth: h.publications > 0 ? 3 : 0 }} />
                                <span className="font-bold text-[#0F172A]">{fmtInt(h.publications)}</span>
                              </div>
                            )}
                          </td>
                          <td className="py-1.5">
                            {h.citations === null ? <span className="text-slate-400">—</span> : (
                              <div className="flex items-center gap-2">
                                <div className="h-2 bg-[#D97706] rounded-sm" style={{ width: `${(h.citations / maxCit) * 100}px`, minWidth: h.citations > 0 ? 3 : 0 }} />
                                <span className="font-bold text-[#0F172A]">{fmtInt(h.citations)}</span>
                              </div>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="mt-1.5 text-[8.5px] text-slate-400 leading-snug">
                    {research.citsVerified ? L.citsNote : L.citsUnverified}
                    {research.citsVerified && research.citsDiff !== 0 && <> {L.citsDiff(research.citsDiff)}</>}
                  </p>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Metodologiya va QR */}
        <div className="mt-4 flex gap-5 items-start">
          <div className="flex-1 text-[9.5px] text-slate-500 leading-relaxed">
            <div className="text-[11px] font-extrabold text-[#0F172A] mb-1">{L.methodTitle}</div>
            <p>{L.methodText}</p>
            <p className="mt-2">
              {L.generated}: <b className="text-slate-600">{today}</b> · {L.license}
            </p>
          </div>
          {profileUrl && (
            <div className="shrink-0 flex flex-col items-center gap-1">
              <div className="p-1.5 bg-white border border-slate-200 rounded-lg">
                <QRCodeSVG value={profileUrl} size={64} level="M" />
              </div>
              <span className="text-[8.5px] text-slate-400">{L.scan}</span>
            </div>
          )}
        </div>

        <PageFooter n={2} />
      </section>
    </div>
  );
};

export default ReportPdf;
