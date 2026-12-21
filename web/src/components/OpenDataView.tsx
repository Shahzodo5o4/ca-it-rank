// Ochiq ma'lumotlar sahifasi. Fayllar ro'yxati, hajmi, qatorlari va namunasi
// public/data/manifest.json dan olinadi (scripts/generate_open_data.py yaratadi).
import React, { useEffect, useState } from "react";
import {
  Download, FileText, Database, Table2, Link2, MapPin, BookOpen, Eye, EyeOff, Copy, Check, FileDown, ShieldCheck,
} from "lucide-react";

type Lang = "UZ" | "EN" | "RU";
interface Manifest {
  cycle: string; publication_period: string; generated: string; license: string;
  rows: Record<string, number>;
  files: Record<string, { bytes: number; sha256: string }>;
  previews: Record<string, Record<string, any>[]>;
}

const T = {
  UZ: {
    tag: "CC BY 4.0 litsenziyasi", title: "Ochiq ma'lumotlar",
    sub: "Reytingdagi har bir raqamni tekshirish uchun kerak bo'lgan barcha ma'lumotlar: yakuniy ballar, xom kirish qiymatlari va har bir OTMga bog'langan nashrlar ro'yxati.",
    cycle: "Tsikl", period: "Nashrlar davri", updated: "Yangilangan", license: "Litsenziya",
    rows: "qator", preview: "Namunani ko'rish", hide: "Yashirish", first5: "Birinchi 5 qator",
    checksum: "SHA-256 nazorat yig'indisi",
    ds: {
      rankings_dataset: ["Reyting natijalari", "Reytingdagi har bir OTMning umumiy bali, ishonch oralig'i, mamlakatdagi o'rni, 5 ta ustun va 13 ta indikator bo'yicha ballari."],
      publications_dataset: ["Yillik nashr va iqtiboslar", "2021–2025 yillar bo'yicha IT nashrlar va ularga iqtiboslar. Yillar yig'indisi jami qiymatga teng."],
      raw_inputs: ["Xom kirish qiymatlari", "Ballar hisoblangan boshlang'ich qiymatlar: mualliflar, nashrlar, iqtiboslar, hamkorlik, infratuzilma tekshiruvlari va boshqalar."],
      linked_works: ["Nashrlar ro'yxati", "Har bir OTMga bog'langan 2021–2025 yillardagi IT nashrlar (OpenAlex ID, DOI, yil). Har bir OTM uchun qatorlar soni uning PALL qiymatiga teng."],
      addresses: ["Manzillar", "OTMlarning rasmiy manzillari, koordinatalari va manba havolasi."],
      data_dictionary: ["Ustunlar izohi", "Har bir to'plamdagi ustunlar nimani anglatishi (o'zbek va ingliz tillarida)."],
    } as Record<string, [string, string]>,
    reportsTitle: "PDF hisobotlar", reportsDesc: "Mintaqaviy tahlil hisoboti (4 sahifa). Har bir universitetning 2 sahifalik hisoboti uning profil sahifasida.",
    analytics: "Tahlil hisoboti",
    sourcesTitle: "Manbalar va litsenziyalar",
    sources: [
      ["OpenAlex", "Nashrlar, iqtiboslar, mualliflar, hamkorlik", "CC0"],
      ["ROR", "Tashkilot identifikatorlari va yozuvlari", "CC0"],
      ["Retraction Watch (Crossref)", "Qaytarib olingan maqolalar", "Ochiq"],
      ["SCImago, CORE, DOAJ, DBLP", "Nashr manbalari sifati va indekslanishi", "Ochiq ro'yxatlar"],
      ["ICPC, CTFtime", "Talabalar musobaqalari natijalari", "Ochiq"],
      ["CA-IT Rank veb-skaneri", "Veb va tarmoq infratuzilmasi tekshiruvlari", "CC BY 4.0"],
    ],
    colSource: "Manba", colUse: "Nima uchun", colLic: "Litsenziya",
    citeTitle: "Qanday iqtibos keltirish kerak",
    cite: (c: string, d: string) => `CA-IT Rank (2026). Markaziy Osiyo IT universitetlari ochiq manba indeksi: ${c} (nashrlar ${d}) [Ma'lumotlar to'plami]. TATU, Milliy va xalqaro reytinglar bo'limi. CC BY 4.0.`,
    copy: "Nusxalash", copied: "Nusxalandi",
    note: "Bo'sh katak — qiymat o'lchanmagan yoki manbada yo'q degani. Xatolik topsangiz, universitet kabineti orqali murojaat qilish imkoniyati tez orada qo'shiladi.",
    loading: "Yuklanmoqda…", failed: "Fayllar ro'yxatini yuklab bo'lmadi.",
  },
  EN: {
    tag: "CC BY 4.0 licence", title: "Open data",
    sub: "Everything needed to check every number in the ranking: final scores, raw inputs and the list of publications linked to each university.",
    cycle: "Cycle", period: "Publication period", updated: "Updated", license: "Licence",
    rows: "rows", preview: "Preview", hide: "Hide", first5: "First 5 rows",
    checksum: "SHA-256 checksum",
    ds: {
      rankings_dataset: ["Ranking results", "Total score, confidence interval, country rank, 5 pillar and 13 indicator scores for every ranked university."],
      publications_dataset: ["Yearly publications and citations", "IT publications and their citations by year, 2021–2025. Yearly values sum to the totals."],
      raw_inputs: ["Raw inputs", "The input values the scores are computed from: authors, publications, citations, collaboration, infrastructure checks and more."],
      linked_works: ["Linked publications", "IT publications 2021–2025 linked to each university (OpenAlex ID, DOI, year). Row count per university equals its PALL."],
      addresses: ["Addresses", "Official university addresses, coordinates and source links."],
      data_dictionary: ["Data dictionary", "What each column in each dataset means (Uzbek and English)."],
    } as Record<string, [string, string]>,
    reportsTitle: "PDF reports", reportsDesc: "Regional analytics report (4 pages). Each university's 2-page report is on its profile page.",
    analytics: "Analytics report",
    sourcesTitle: "Sources and licences",
    sources: [
      ["OpenAlex", "Publications, citations, authors, collaboration", "CC0"],
      ["ROR", "Organisation identifiers and records", "CC0"],
      ["Retraction Watch (Crossref)", "Retracted articles", "Open"],
      ["SCImago, CORE, DOAJ, DBLP", "Venue quality and indexing", "Open lists"],
      ["ICPC, CTFtime", "Student competition results", "Open"],
      ["CA-IT Rank web scanner", "Web and network infrastructure checks", "CC BY 4.0"],
    ],
    colSource: "Source", colUse: "Used for", colLic: "Licence",
    citeTitle: "How to cite",
    cite: (c: string, d: string) => `CA-IT Rank (2026). Central Asia IT University Open Source Index: ${c} (publications ${d}) [Dataset]. TUIT, National and International Rankings Department. CC BY 4.0.`,
    copy: "Copy", copied: "Copied",
    note: "An empty cell means the value was not measured or is not available at the source. A way to report errors through the university cabinet is coming soon.",
    loading: "Loading…", failed: "Could not load the file list.",
  },
  RU: {
    tag: "Лицензия CC BY 4.0", title: "Открытые данные",
    sub: "Всё, что нужно для проверки каждого числа в рейтинге: итоговые баллы, исходные значения и список публикаций, привязанных к каждому вузу.",
    cycle: "Цикл", period: "Период публикаций", updated: "Обновлено", license: "Лицензия",
    rows: "строк", preview: "Просмотр", hide: "Скрыть", first5: "Первые 5 строк",
    checksum: "Контрольная сумма SHA-256",
    ds: {
      rankings_dataset: ["Результаты рейтинга", "Общий балл, доверительный интервал, место в стране, баллы по 5 столпам и 13 индикаторам для каждого вуза рейтинга."],
      publications_dataset: ["Публикации и цитирования по годам", "IT-публикации и их цитирования по годам, 2021–2025. Сумма по годам равна итогу."],
      raw_inputs: ["Исходные значения", "Значения, из которых рассчитаны баллы: авторы, публикации, цитирования, сотрудничество, проверки инфраструктуры и др."],
      linked_works: ["Список публикаций", "IT-публикации 2021–2025, привязанные к каждому вузу (OpenAlex ID, DOI, год). Число строк по вузу равно его PALL."],
      addresses: ["Адреса", "Официальные адреса вузов, координаты и ссылки на источник."],
      data_dictionary: ["Описание столбцов", "Что означает каждый столбец в каждом наборе (на узбекском и английском)."],
    } as Record<string, [string, string]>,
    reportsTitle: "PDF-отчёты", reportsDesc: "Региональный аналитический отчёт (4 страницы). Отчёт каждого вуза (2 страницы) — на странице его профиля.",
    analytics: "Аналитический отчёт",
    sourcesTitle: "Источники и лицензии",
    sources: [
      ["OpenAlex", "Публикации, цитирования, авторы, сотрудничество", "CC0"],
      ["ROR", "Идентификаторы и записи организаций", "CC0"],
      ["Retraction Watch (Crossref)", "Отозванные статьи", "Открыто"],
      ["SCImago, CORE, DOAJ, DBLP", "Качество и индексация изданий", "Открытые списки"],
      ["ICPC, CTFtime", "Результаты студенческих соревнований", "Открыто"],
      ["Веб-сканер CA-IT Rank", "Проверки веб- и сетевой инфраструктуры", "CC BY 4.0"],
    ],
    colSource: "Источник", colUse: "Для чего", colLic: "Лицензия",
    citeTitle: "Как цитировать",
    cite: (c: string, d: string) => `CA-IT Rank (2026). Индекс открытых источников IT-университетов Центральной Азии: ${c} (публикации ${d}) [Набор данных]. ТУИТ, отдел национальных и международных рейтингов. CC BY 4.0.`,
    copy: "Копировать", copied: "Скопировано",
    note: "Пустая ячейка означает, что значение не измерено или отсутствует в источнике. Возможность сообщить об ошибке через кабинет вуза скоро появится.",
    loading: "Загрузка…", failed: "Не удалось загрузить список файлов.",
  },
};

const DATASETS: { key: string; icon: any; color: string; bg: string; formats: string[] }[] = [
  { key: "rankings_dataset", icon: FileText, color: "#2563EB", bg: "#EFF6FF", formats: ["xlsx", "csv", "json"] },
  { key: "publications_dataset", icon: Database, color: "#0D9488", bg: "#F0FDFA", formats: ["xlsx", "csv", "json"] },
  { key: "raw_inputs", icon: Table2, color: "#7C3AED", bg: "#F5F3FF", formats: ["xlsx", "csv", "json"] },
  { key: "linked_works", icon: Link2, color: "#D97706", bg: "#FFFBEB", formats: ["xlsx", "csv"] },
  { key: "addresses", icon: MapPin, color: "#DC2626", bg: "#FEF2F2", formats: ["xlsx", "csv", "json"] },
  { key: "data_dictionary", icon: BookOpen, color: "#0891B2", bg: "#ECFEFF", formats: ["xlsx", "csv"] },
];

const fmtSize = (b: number) => (b >= 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);
const nf = (n: number) => n.toLocaleString("en-US").replace(/,/g, " ");

function Preview({ rows }: { rows: Record<string, any>[] }) {
  if (!rows?.length) return null;
  const cols = Object.keys(rows[0]);
  return (
    <div className="mt-4 overflow-x-auto rounded-xl border border-slate-200">
      <table className="text-[11px] whitespace-nowrap">
        <thead className="bg-slate-50 text-slate-500">
          <tr>{cols.map((c) => <th key={c} className="px-2.5 py-2 text-left font-bold">{c}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-t border-slate-100">
              {cols.map((c) => (
                <td key={c} className="px-2.5 py-1.5 text-slate-700 max-w-[260px] truncate" title={r[c] == null ? "" : String(r[c])}>
                  {r[c] == null || r[c] === "" ? <span className="text-slate-300">—</span> : String(r[c])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function OpenDataView({ lang }: { lang: Lang }) {
  const L = T[lang] || T.UZ;
  const [man, setMan] = useState<Manifest | null>(null);
  const [err, setErr] = useState(false);
  const [open, setOpen] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    fetch("./data/manifest.json").then((r) => (r.ok ? r.json() : Promise.reject())).then(setMan).catch(() => setErr(true));
  }, []);

  const citeText = man ? L.cite(man.cycle, man.publication_period.replace("-", "–")) : "";
  const copyCite = async () => {
    try { await navigator.clipboard.writeText(citeText); setCopied(true); setTimeout(() => setCopied(false), 1800); } catch { /* ruxsat yo'q */ }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12">
      {/* Sarlavha */}
      <div className="mb-8 pb-6 border-b border-[rgba(15,23,42,0.07)]">
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-bold tracking-wider uppercase bg-[#EFF6FF] text-[#2563EB] border border-[#DBEAFE] mb-3">{L.tag}</span>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#0F172A]">{L.title}</h1>
        <p className="text-sm text-[#64748B] mt-1.5 max-w-3xl leading-relaxed">{L.sub}</p>
        {man && (
          <div className="flex flex-wrap gap-2 mt-4 text-xs">
            {[[L.cycle, man.cycle], [L.period, man.publication_period.replace("-", "–")], [L.updated, man.generated], [L.license, man.license]].map(([k, v]) => (
              <span key={k} className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-slate-500">
                {k}: <b className="text-[#0F172A]">{v}</b>
              </span>
            ))}
          </div>
        )}
      </div>

      {err && <p className="text-sm text-red-600 mb-6">{L.failed}</p>}
      {!man && !err && <p className="text-sm text-slate-400 mb-6">{L.loading}</p>}

      {/* To'plamlar */}
      {man && (
        <div className="grid md:grid-cols-2 gap-6 mb-10">
          {DATASETS.map((d) => {
            const [title, desc] = L.ds[d.key];
            const rows = man.rows[d.key] ?? man.previews[d.key]?.length;
            const hasPreview = !!man.previews[d.key]?.length;
            const isOpen = open === d.key;
            return (
              <div key={d.key} className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col min-w-0">
                <div className="flex items-start gap-4">
                  <div className="w-12 h-12 rounded-2xl flex items-center justify-center shrink-0" style={{ background: d.bg, color: d.color }}>
                    <d.icon size={24} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-baseline gap-x-2">
                      <h3 className="font-extrabold text-lg text-[#0F172A]">{title}</h3>
                      {rows != null && d.key !== "data_dictionary" && <span className="text-xs font-bold text-slate-400">{nf(rows)} {L.rows}</span>}
                    </div>
                    <p className="text-xs text-[#64748B] mt-1 leading-relaxed">{desc}</p>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2 mt-5">
                  {d.formats.map((f) => {
                    const name = `${d.key}.${f}`;
                    const meta = man.files[name];
                    if (!meta) return null;
                    return (
                      <a key={f} href={`./data/${name}`} download title={`${L.checksum}: ${meta.sha256}`}
                        className="inline-flex items-center gap-2 py-2 px-3.5 rounded-xl text-white font-bold text-xs transition-opacity hover:opacity-90"
                        style={{ background: f === "xlsx" ? d.color : "#0F172A" }}>
                        <Download size={14} /> {f.toUpperCase()}
                        <span className="font-medium opacity-70">{fmtSize(meta.bytes)}</span>
                      </a>
                    );
                  })}
                  {hasPreview && (
                    <button onClick={() => setOpen(isOpen ? null : d.key)}
                      className="inline-flex items-center gap-2 py-2 px-3.5 rounded-xl bg-slate-100 text-slate-600 font-bold text-xs hover:bg-slate-200">
                      {isOpen ? <EyeOff size={14} /> : <Eye size={14} />} {isOpen ? L.hide : L.preview}
                    </button>
                  )}
                </div>
                {isOpen && (
                  <>
                    <p className="text-[11px] text-slate-400 mt-4">{L.first5}</p>
                    <Preview rows={man.previews[d.key]} />
                  </>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* PDF hisobotlar */}
      <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-10 flex flex-col md:flex-row md:items-center gap-4 justify-between">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-2xl bg-slate-100 text-slate-700 flex items-center justify-center shrink-0"><FileDown size={24} /></div>
          <div>
            <h3 className="font-extrabold text-lg text-[#0F172A]">{L.reportsTitle}</h3>
            <p className="text-xs text-[#64748B] mt-1">{L.reportsDesc}</p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {(["uz", "en", "ru"] as const).map((l) => (
            <a key={l} href={`./reports/${l}/analytics.pdf`} download
              className="inline-flex items-center gap-2 py-2 px-3.5 rounded-xl bg-[#0F172A] text-white font-bold text-xs hover:bg-[#1E293B]">
              <Download size={14} /> {L.analytics} · {l.toUpperCase()}
            </a>
          ))}
        </div>
      </div>

      <div className="grid lg:grid-cols-5 gap-6">
        {/* Manbalar */}
        <div className="lg:col-span-3 p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
          <h3 className="font-extrabold text-lg text-[#0F172A] mb-4 flex items-center gap-2"><ShieldCheck size={20} className="text-[#0D9488]" />{L.sourcesTitle}</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-200">
                  <th className="py-2 pr-3 font-bold">{L.colSource}</th><th className="py-2 pr-3 font-bold">{L.colUse}</th><th className="py-2 font-bold">{L.colLic}</th>
                </tr>
              </thead>
              <tbody>
                {L.sources.map(([s, u, lic]) => (
                  <tr key={s} className="border-b border-slate-100 last:border-0">
                    <td className="py-2.5 pr-3 font-bold text-[#0F172A]">{s}</td>
                    <td className="py-2.5 pr-3 text-slate-600">{u}</td>
                    <td className="py-2.5"><span className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-600 text-xs font-bold whitespace-nowrap">{lic}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-slate-500 mt-4 leading-relaxed">{L.note}</p>
        </div>

        {/* Iqtibos */}
        <div className="lg:col-span-2 lg:self-start p-6 rounded-3xl bg-[#0F172A] text-white shadow-xs flex flex-col">
          <h3 className="font-extrabold text-lg mb-3">{L.citeTitle}</h3>
          <p className="text-sm text-slate-300 leading-relaxed font-mono">{citeText}</p>
          <button onClick={copyCite} disabled={!citeText}
            className="mt-4 self-start inline-flex items-center gap-2 py-2 px-3.5 rounded-xl bg-white text-[#0F172A] font-bold text-xs hover:bg-slate-100 disabled:opacity-50">
            {copied ? <Check size={14} /> : <Copy size={14} />} {copied ? L.copied : L.copy}
          </button>
        </div>
      </div>
    </div>
  );
}
