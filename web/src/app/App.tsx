import * as Tabs from "@radix-ui/react-tabs";
import * as TooltipPrimitive from "@radix-ui/react-tooltip";
import React, { useState, useRef, useMemo, useEffect, createContext, useContext } from "react";
import {
  AreaChart, Area, BarChart, Bar, LineChart, Line, ComposedChart,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, ReferenceLine,
  ScatterChart, Scatter, ZAxis, LabelList,
} from "recharts";
import {
  Search, ChevronDown, ChevronUp, ChevronRight, ChevronLeft,
  X, Menu, ArrowRight, ArrowUpRight, ArrowDownRight, Minus,
  TrendingUp, TrendingDown, Download, Share2, RotateCcw,
  ExternalLink, Pin, GitCompare, BookOpen, FileText, Database,
  Code2, Globe, MapPin, Building2, Users, GraduationCap,
  Microscope, Lightbulb, Handshake, ShieldCheck, RefreshCw,
  CheckCircle2, AlertCircle, Clock, Zap, Activity, BarChart2,
  Layers, Award, FlaskConical, Eye, Scale, Cpu, Terminal,
  Key, Lock, Mail, Phone, Send, Star, ArrowUpDown,
  Twitter, Linkedin, Github, Youtube, SlidersHorizontal, Check,
  Info, Filter, Copy, Calendar, XCircle,
  Building, Target, Rocket, Briefcase, Quote, Unlock, Printer,
  LineChart as LucideLineChart
} from "lucide-react";

import { UNIVERSITIES, PILLARS, INDICATORS, META, COUNTRY_STATS, SCORE_DIST, University, Pillar, Indicator, CountryStat } from "../data/rankdata";
import { TRANSLATIONS, Lang } from "../data/i18n";
import { researchByYear, localLogo } from "../data/research";
import { REGION_AGG, COUNTRY_AGG, STATUS } from "../data/analytics";

// Logo: avval lokal nusxa (public/logos), bo'lmasa rankdata dagi manzil
const logoOf = (u: { id: string; logo?: string }) => localLogo(u.id) || u.logo || "";

// Logo yuklanmasa (tashqi manzil ishlamasa) qisqartma monogrammasi ko'rsatiladi —
// buzilgan rasm belgisi chiqmasligi uchun.
function UniLogo({ uni, className, imgClassName, fallbackClassName, letters = 3 }: {
  uni: { id: string; logo?: string; short: string; name: string };
  className?: string; imgClassName?: string; fallbackClassName?: string; letters?: number;
}) {
  const src = logoOf(uni);
  const [failed, setFailed] = useState(false);
  useEffect(() => { setFailed(false); }, [src]);
  if (!src || failed) {
    return <span className={fallbackClassName}>{(uni.short || uni.id).slice(0, letters)}</span>;
  }
  return (
    <img src={src} alt={uni.name} title={uni.name} className={imgClassName || className} onError={() => setFailed(true)} />
  );
}
import { ReportPdf } from "../components/ReportPdf";
import { UniMap } from "../components/UniMap";
import { CompareReportPdf } from "../components/CompareReportPdf";
import { UniFacts } from "../components/UniFacts";
import { AnalyticsReportPdf } from "../components/AnalyticsReportPdf";
import OpenDataView from "../components/OpenDataView";
import AboutView from "../components/AboutView";
import MethodologyRules from "../components/MethodologyRules";

// ─────────────────────────────────────────────────────────────────────────────
// PALETTE & TOKENS
// ─────────────────────────────────────────────────────────────────────────────
const NAVY = "#0F172A";
const BLUE = "#2563EB";
const TEAL = "#14B8A6";
const TIMURID_BLUE = "#1E3A8A";
const TURQUOISE = "#0D9488";
const GOLD = "#D97706";
const PILLAR_COLORS = [TIMURID_BLUE, TURQUOISE, "#7C3AED", GOLD, "#0891B2"];

const COUNTRY_COLORS: Record<string, string> = {
  "UZ": "#2563EB", 
  "KZ": "#EAB308", 
  "KG": "#16A34A", 
  "TJ": "#DC2626", 
  "TM": "#0891B2"  
};

const FLAG_MAP: Record<string, string> = {
  Uzbekistan: "🇺🇿",
  Kazakhstan: "🇰🇿",
  Kyrgyzstan: "🇰🇬",
  Tajikistan: "🇹🇯",
  Turkmenistan: "🇹🇲",
  UZ: "🇺🇿",
  KZ: "🇰🇿",
  KG: "🇰🇬",
  TJ: "🇹🇯",
  TM: "🇹🇲"
};

// ─────────────────────────────────────────────────────────────────────────────
// ROUTER & APP CONTEXT
// ─────────────────────────────────────────────────────────────────────────────
type Page = "home" | "rankings" | "universities" | "university" | "analytics" | "methodology" | "opendata" | "about" | "contact" | "signin" | "compare";

interface AppContextType {
  page: Page;
  go: (p: Page, uniSlug?: string) => void;
  selectedUniSlug: string;
  lang: Lang;
  setLang: (l: Lang) => void;
  t: any;
  pinned: string[];
  togglePin: (id: string) => void;
  clearPins: () => void;
  searchQuery: string;
  setSearchQuery: (q: string) => void;
}

const AppCtx = createContext<AppContextType>({
  page: "home",
  go: () => {},
  selectedUniSlug: "",
  lang: "UZ",
  setLang: () => {},
  t: TRANSLATIONS.UZ,
  pinned: [],
  togglePin: () => {},
  clearPins: () => {},
  searchQuery: "",
  setSearchQuery: () => {},
});

const useApp = () => useContext(AppCtx);

// ─────────────────────────────────────────────────────────────────────────────
// REUSABLE UI COMPONENTS
// ─────────────────────────────────────────────────────────────────────────────
function Logo({ sm }: { sm?: boolean }) {
  const { go } = useApp();
  const sz = sm ? 28 : 34;
  return (
    <button onClick={() => go("home")} className="flex items-center gap-2.5 select-none shrink-0 hover:opacity-90 transition-opacity text-left cursor-pointer">
      <svg width={sz} height={sz} viewBox="0 0 80 80" fill="none">
        <polygon points="40,4 52,22 40,18 28,22" fill={TEAL} />
        <polygon points="76,40 58,52 62,40 58,28" fill={BLUE} />
        <polygon points="40,76 28,58 40,62 52,58" fill={NAVY} />
        <polygon points="4,40 22,28 18,40 22,52" fill={TEAL} />
        <circle cx="40" cy="40" r="17" fill={NAVY} />
        <rect x="29" y="44" width="5" height="8" rx="1" fill={TEAL} />
        <rect x="37" y="38" width="5" height="14" rx="1" fill={BLUE} />
        <rect x="45" y="32" width="5" height="20" rx="1" fill="#fff" />
      </svg>
      {!sm && (
        <div className="flex flex-col leading-none">
          <span className="font-extrabold text-[17px] tracking-tight text-[#0F172A]">
            CA-IT <span className="text-[#2563EB]">RANK</span>
          </span>
          <span className="text-[8px] tracking-[0.14em] text-[#14B8A6] font-bold uppercase mt-0.5">
            Central Asia IT University Ranking
          </span>
        </div>
      )}
    </button>
  );
}

function SectionTag({ children }: { children: React.ReactNode }) {
  return (
    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-bold tracking-wider uppercase bg-[#EFF6FF] text-[#2563EB] border border-[#DBEAFE] mb-3">
      {children}
    </span>
  );
}

function PageHeader({ tag, title, sub, children }: { tag: string; title: React.ReactNode; sub?: string; children?: React.ReactNode }) {
  return (
    <div className="mb-8 pb-6 border-b border-[rgba(15,23,42,0.07)]">
      <SectionTag>{tag}</SectionTag>
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#0F172A]">{title}</h1>
          {sub && <p className="text-sm text-[#64748B] mt-1.5 max-w-3xl leading-relaxed">{sub}</p>}
        </div>
        {children && <div className="shrink-0">{children}</div>}
      </div>
    </div>
  );
}

function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload || !payload.length) return null;
  return (
    <div className="bg-[#0F172A] text-white px-3.5 py-2.5 rounded-xl shadow-xl text-xs border border-slate-700">
      <p className="font-bold text-slate-200 mb-1">{label}</p>
      {payload.map((p: any, i: number) => (
        <div key={i} className="flex items-center justify-between gap-4 py-0.5">
          <span className="flex items-center gap-1.5 text-slate-400">
            <span className="w-2 h-2 rounded-full" style={{ background: p.color || p.fill }} />
            {p.name}:
          </span>
          <span className="font-bold text-white">{typeof p.value === 'number' ? p.value.toFixed(1) : p.value}</span>
        </div>
      ))}
    </div>
  );
}

function CountryBadge({ country, size = "md" }: { country: string; size?: "sm" | "md" | "lg" }) {
  const code = country === "Uzbekistan" ? "UZ" : 
               country === "Kazakhstan" ? "KZ" : 
               country === "Kyrgyzstan" ? "KG" : 
               country === "Tajikistan" ? "TJ" : 
               country === "Turkmenistan" ? "TM" : country.substring(0,2).toUpperCase();
  const szClass = size === "sm" ? "w-7 h-5 text-[9px]" : size === "lg" ? "w-14 h-9 text-base" : "w-10 h-6 text-[11px]";
  return (
    <div className={`flex items-center justify-center font-black tracking-widest text-[#1E3A8A] bg-[#EFF6FF] border border-[#BFDBFE] rounded-[4px] shrink-0 ${szClass}`}>
      {code}
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// NAVBAR & FOOTER
// ─────────────────────────────────────────────────────────────────────────────
function Navbar() {
  const { page, go, lang, setLang, t, pinned } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navLinks: { label: string; page: Page; badge?: number }[] = [
    { label: t.nav.rankings, page: "rankings", badge: UNIVERSITIES.length },
    { label: t.nav.universities, page: "universities" },
    { label: t.nav.analytics, page: "analytics" },
    { label: t.nav.methodology, page: "methodology" },
    { label: t.nav.openData, page: "opendata" },
    { label: t.nav.about, page: "about" },
    { label: t.nav.contact, page: "contact" },
  ];

  return (
    <header className="fixed top-0 inset-x-0 z-50 bg-white/95 backdrop-blur-md border-b border-[rgba(15,23,42,0.08)] shadow-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-[60px] flex items-center justify-between gap-4">
        <Logo />

        <nav className="hidden lg:flex items-center gap-1">
          {navLinks.map(({ label, page: p, badge }) => (
            <button
              key={p}
              onClick={() => go(p)}
              className={`text-[13px] font-semibold px-3 py-1.5 rounded-lg transition-all flex items-center gap-1.5 cursor-pointer whitespace-nowrap ${
                page === p
                  ? "bg-[#EFF6FF] text-[#2563EB]"
                  : "text-[#64748B] hover:text-[#0F172A] hover:bg-[#F8FAFC]"
              }`}
            >
              {label}
              {badge && (
                <span className={`text-[10px] px-1.5 py-0.2 rounded-full font-bold ${page === p ? "bg-[#2563EB] text-white" : "bg-[#F1F5F9] text-[#64748B]"}`}>
                  {badge}
                </span>
              )}
            </button>
          ))}
        </nav>

        <div className="hidden lg:flex items-center gap-3">
          {pinned.length > 0 && (
            <button
              onClick={() => go("compare")}
              className="flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-lg bg-[#EFF6FF] text-[#2563EB] border border-[#BFDBFE] cursor-pointer"
            >
              <Pin size={12} className="fill-[#2563EB]" />
              <span>{pinned.length} {t.nav.compare}</span>
            </button>
          )}

          {/* Language Switcher */}
          <div className="flex items-center bg-[#F1F5F9] p-0.5 rounded-lg border border-[rgba(15,23,42,0.06)]">
            {(["UZ", "EN", "RU"] as Lang[]).map((l) => (
              <button
                key={l}
                onClick={() => setLang(l)}
                className={`text-[11px] font-bold px-2 py-1 rounded-md transition-all cursor-pointer ${
                  lang === l
                    ? "bg-white text-[#2563EB] shadow-xs"
                    : "text-[#64748B] hover:text-[#0F172A]"
                }`}
              >
                {l}
              </button>
            ))}
          </div>

          <button
            onClick={() => go("signin")}
            className="text-[12px] font-bold px-3.5 py-2 rounded-xl bg-[#0F172A] text-white hover:bg-[#1E293B] transition-all shadow-xs cursor-pointer"
          >
            {t.nav.signIn}
          </button>
        </div>

        {/* Mobile menu trigger */}
        <div className="flex lg:hidden items-center gap-2">
          <div className="flex items-center bg-[#F1F5F9] p-0.5 rounded-lg">
            {(["UZ", "EN", "RU"] as Lang[]).map((l) => (
              <button
                key={l}
                onClick={() => setLang(l)}
                className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                  lang === l ? "bg-white text-[#2563EB]" : "text-[#64748B]"
                }`}
              >
                {l}
              </button>
            ))}
          </div>
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="p-1.5 text-[#64748B] hover:text-[#0F172A] rounded-lg hover:bg-slate-100"
          >
            {mobileOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>

      {/* Mobile dropdown */}
      {mobileOpen && (
        <div className="lg:hidden border-t border-[rgba(15,23,42,0.06)] bg-white px-4 py-4 flex flex-col gap-1 shadow-lg">
          {navLinks.map(({ label, page: p, badge }) => (
            <button
              key={p}
              onClick={() => {
                go(p);
                setMobileOpen(false);
              }}
              className={`text-sm font-semibold py-2 px-3 rounded-lg text-left transition-colors flex items-center justify-between ${
                page === p ? "bg-[#EFF6FF] text-[#2563EB]" : "text-[#64748B]"
              }`}
            >
              <span>{label}</span>
              {badge && (
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-100 font-bold">
                  {badge}
                </span>
              )}
            </button>
          ))}
          <button
            onClick={() => {
              go("signin");
              setMobileOpen(false);
            }}
            className="mt-2 text-sm font-bold py-2.5 px-4 rounded-xl bg-[#0F172A] text-white text-center"
          >
            {t.nav.signIn}
          </button>
        </div>
      )}
    </header>
  );
}

function Footer() {
  const { go, t, lang } = useApp();
  return (
    <footer className="bg-[#0F172A] text-slate-400 py-14 px-4 sm:px-6 border-t border-slate-800 mt-20">
      <div className="max-w-7xl mx-auto">
        <div className="grid md:grid-cols-4 gap-10 mb-12">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2.5 select-none mb-4">
              <svg width={32} height={32} viewBox="0 0 80 80" fill="none">
                <polygon points="40,4 52,22 40,18 28,22" fill={TEAL} />
                <polygon points="76,40 58,52 62,40 58,28" fill={BLUE} />
                <polygon points="40,76 28,58 40,62 52,58" fill="#fff" />
                <polygon points="4,40 22,28 18,40 22,52" fill={TEAL} />
                <circle cx="40" cy="40" r="17" fill="#1E293B" />
                <rect x="29" y="44" width="5" height="8" rx="1" fill={TEAL} />
                <rect x="37" y="38" width="5" height="14" rx="1" fill={BLUE} />
                <rect x="45" y="32" width="5" height="20" rx="1" fill="#fff" />
              </svg>
              <div className="flex flex-col leading-none">
                <span className="font-extrabold text-[16px] tracking-tight text-white">
                  CA-IT <span className="text-[#2563EB]">RANK</span>
                </span>
                <span className="text-[8px] tracking-[0.14em] text-[#14B8A6] font-bold uppercase mt-0.5">
                  Central Asia IT University Ranking
                </span>
              </div>
            </div>
            <p className="text-sm text-slate-400 leading-relaxed max-w-md">
              {t.hero.subtitle}
            </p>
            <div className="mt-4 p-3 rounded-xl bg-slate-800/80 border border-slate-700 text-xs text-slate-300">
              {t.hero.namingNotice}
            </div>
          </div>

          <div>
            <p className="text-[11px] font-bold text-white uppercase tracking-wider mb-4">Platform</p>
            <div className="flex flex-col gap-2 text-sm">
              <button onClick={() => go("rankings")} className="text-left hover:text-white transition-colors cursor-pointer">{t.nav.rankings}</button>
              <button onClick={() => go("analytics")} className="text-left hover:text-white transition-colors cursor-pointer">{t.nav.analytics}</button>
              <button onClick={() => go("methodology")} className="text-left hover:text-white transition-colors cursor-pointer">{t.nav.methodology}</button>
              <button onClick={() => go("opendata")} className="text-left hover:text-white transition-colors cursor-pointer">{t.nav.openData}</button>
            </div>
          </div>

          <div>
            <p className="text-[11px] font-bold text-white uppercase tracking-wider mb-4">Organization</p>
            <div className="flex flex-col gap-2 text-sm">
              <button onClick={() => go("about")} className="text-left hover:text-white transition-colors cursor-pointer">{t.nav.about}</button>
              <button onClick={() => go("contact")} className="text-left hover:text-white transition-colors cursor-pointer">{t.nav.contact}</button>
              <button onClick={() => go("signin")} className="text-left hover:text-white transition-colors cursor-pointer">{t.nav.signIn}</button>
              <span className="text-slate-500">
                {lang === "EN" ? "Operator: Tashkent University of Information Technologies named after Muhammad al-Khwarizmi"
                  : lang === "RU" ? "Оператор: Ташкентский университет информационных технологий имени Мухаммада аль-Хорезми"
                  : "Operator: Muhammad al-Xorazmiy nomidagi Toshkent axborot texnologiyalari universiteti"}
              </span>
            </div>
          </div>
        </div>

        <div className="pt-6 border-t border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-500">
          <p>© 2026 CA-IT Rank. {t.footer.rights}</p>
          <p>
            {t.footer.license} · <span className="text-[#14B8A6]">CC BY 4.0</span>
          </p>
        </div>
      </div>
    </footer>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// 1. HOME / LANDING PAGE
// ─────────────────────────────────────────────────────────────────────────────
function LandingPage() {
  const { go, t, lang } = useApp();
  const top5 = useMemo(() => UNIVERSITIES.slice(0, 5), []);
  const top1 = top5[0];

  const CustomRadarTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-[#0F172A] text-white text-[11px] p-3 shadow-xl border border-slate-700">
          <p className="font-bold text-slate-200 mb-1.5">{data.subject}</p>
          <div className="flex items-center justify-between gap-4 py-0.5">
            <span className="text-slate-400">{t.university.radarTooltipMastery}</span>
            <span className="font-bold text-[#14B8A6]">{data.A.toFixed(1)}%</span>
          </div>
          <div className="flex items-center justify-between gap-4 py-0.5 mt-1 border-t border-slate-700/50 pt-1.5">
            <span className="text-slate-400">{t.university.radarTooltipScore}</span>
            <span className="font-mono text-white">{data.rawScore.toFixed(1)} <span className="text-slate-500">/ {data.maxScore}</span></span>
          </div>
        </div>
      );
    }
    return null;
  };

  const renderMiniRadar = (uni: University) => {
    const radarData = PILLARS.map((p, i) => ({
      subject: lang === "EN" ? p.name_en : lang === "RU" ? p.name_ru : p.name_uz,
      A: uni.p[i] || 0,
      rawScore: uni.praw[i] || 0,
      maxScore: p.nominal,
      fullMark: 100,
    }));
    return (
      <ResponsiveContainer width="100%" height={250}>
        <RadarChart cx="50%" cy="50%" outerRadius="70%" data={radarData}>
          <PolarGrid stroke="rgba(15,23,42,0.1)" />
          <PolarAngleAxis dataKey="subject" tick={{ fill: '#64748B', fontSize: 10, fontWeight: 700 }} />
          <Radar name={uni.name} dataKey="A" stroke="#0D9488" strokeWidth={2} fill="#14B8A6" fillOpacity={0.2} />
          <Tooltip content={<CustomRadarTooltip />} />
        </RadarChart>
      </ResponsiveContainer>
    );
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12">
      
      {/* 1. Hero Section (2 columns) */}
      <div className="py-12 sm:py-16 flex flex-col lg:flex-row items-center gap-12 lg:gap-8 border-b border-slate-200/60 pb-16">
        <div className="flex-1 text-left">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-100 border border-slate-200 text-[11px] font-bold tracking-widest text-[#1E3A8A] uppercase mb-6">
            <CheckCircle2 size={14} className="text-[#0D9488]" />
            {t.hero.tag}
          </div>
          <h1 
            className="text-4xl sm:text-5xl lg:text-5xl xl:text-[54px] font-black text-[#0F172A] tracking-tight leading-[1.15] mb-6"
            style={{ textWrap: 'balance' }}
          >
            {t.hero.title} <span className="text-[#1E3A8A]">{t.hero.titleHighlight}</span> {t.hero.titleEnd}
          </h1>
          <p className="text-lg text-slate-500 leading-relaxed max-w-xl mb-8">
            {t.hero.subtitle}
          </p>
          <div className="flex flex-wrap items-center gap-4">
            <button
              onClick={() => go("rankings")}
              className="inline-flex items-center gap-2 text-sm font-bold px-7 py-4 rounded-none bg-[#1E3A8A] text-white hover:bg-[#0F172A] transition-all cursor-pointer border border-[#1E3A8A]"
            >
              <BarChart2 size={16} />
              {t.hero.exploreBtn}
            </button>
            <button
              onClick={() => go("methodology")}
              className="inline-flex items-center gap-2 text-sm font-bold px-7 py-4 rounded-none bg-white text-[#0F172A] border border-slate-300 hover:bg-slate-50 transition-all cursor-pointer"
            >
              <BookOpen size={16} />
              {t.hero.methodologyBtn}
            </button>
          </div>
        </div>

        {/* Hero Right: Index Card */}
        {top1 && (
          <div className="flex-1 w-full max-w-md lg:max-w-none mx-auto lg:pl-10">
            <div className="bg-white border border-slate-200 shadow-2xl p-6 relative">
              <div className="absolute -top-3 -right-3 w-12 h-12 bg-[#D97706] text-white font-black text-xl flex items-center justify-center border-4 border-white shadow-sm font-mono z-10">
                #1
              </div>
              <div className="flex items-start justify-between mb-4">
                <div>
                  <div className="flex items-center gap-2 mb-2">
                    <CountryBadge country={top1.country} size="sm" />
                    <span className="font-mono text-[10px] text-slate-400 font-bold uppercase tracking-widest">{t.hero.liveIndexLeader}</span>
                  </div>
                  <h3 className="text-xl font-black text-[#0F172A] leading-tight pr-4 hover:text-[#1E3A8A] cursor-pointer transition-colors" onClick={() => go("university", top1.slug)}>
                    {top1.name}
                  </h3>
                  <div className="mt-2 text-xs font-mono text-slate-500 flex items-center gap-3">
                    <span className="flex items-center gap-1"><Database size={12}/> ROR: {top1.id}</span>
                    <span className="flex items-center gap-1"><Activity size={12}/> CI: [{(top1?.ci_low || 0).toFixed(1)} - {(top1?.ci_high || 0).toFixed(1)}]</span>
                  </div>
                </div>
              </div>
              <div className="border-t border-slate-100 pt-4 relative -mx-2">
                {renderMiniRadar(top1)}
                <div className="absolute bottom-0 left-4 text-4xl font-black font-mono text-[#0F172A]">
                  {(top1?.total || 0).toFixed(1)}
                  <span className="text-base text-slate-400 font-sans font-bold ml-1">/ 100</span>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 2. KPI Ticker */}
      <div className="flex flex-wrap sm:flex-nowrap border-b border-slate-200/60 mb-20">
        {[
          { label: t.hero.statTotalUnis, value: META.totalScanned },
          { label: t.hero.statRankedUnis, value: META.totalRanked },
          { label: t.hero.statPillars, value: "5" },
          { label: t.hero.statActiveInd, value: META.nActiveIndicators },
        ].map((st, i) => (
          <div key={i} className="flex-1 p-6 border-b sm:border-b-0 sm:border-r border-slate-200/60 last:border-0 hover:bg-slate-50 transition-colors">
            <p className="text-[10px] font-bold text-slate-400 tracking-[0.2em] uppercase mb-2">{st.label}</p>
            <p className="text-4xl font-mono font-light text-[#0F172A]">{st.value}</p>
          </div>
        ))}
      </div>

      {/* 3. Top 5 Universities Spotlight */}
      <div className="mb-24">
        <div className="flex items-end justify-between mb-8 border-b border-slate-200/60 pb-4">
          <div>
            <span className="text-[10px] font-bold text-slate-400 tracking-[0.2em] uppercase mb-1 block">Live Index</span>
            <h2 className="text-3xl font-black text-[#0F172A] tracking-tight">Top-5 {t.nav.universities}</h2>
          </div>
          <button
            onClick={() => go("rankings")}
            className="text-xs font-bold font-mono text-[#1E3A8A] hover:text-[#0F172A] flex items-center gap-2 cursor-pointer uppercase tracking-wider transition-colors"
          >
            {t.nav.rankings} <ArrowRight size={14} />
          </button>
        </div>

        <div className="flex flex-col">
          {top5.map((u, idx) => (
            <div
              key={u.id}
              onClick={() => go("university", u.slug)}
              className="group relative py-6 border-b border-slate-200 hover:bg-slate-50 transition-colors flex items-center gap-4 sm:gap-6 cursor-pointer px-2 sm:px-4"
            >
              <div className={`w-12 sm:w-16 text-4xl sm:text-5xl font-black font-mono shrink-0 transition-colors ${idx === 0 ? "text-[#D97706]" : "text-slate-200 group-hover:text-slate-300"}`}>
                0{u.rank}
              </div>
              
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 sm:gap-3 mb-1.5">
                  <CountryBadge country={u.country} size="sm" />
                  <span className="text-xs px-2 py-0.5 bg-slate-200 text-slate-700 font-bold tracking-widest font-mono hidden sm:inline-block">{u.short}</span>
                  <span className="text-[10px] font-mono text-slate-400 truncate">ROR: {u.id}</span>
                </div>
                <h3 className="font-bold text-base sm:text-lg text-[#0F172A] group-hover:text-[#1E3A8A] transition-colors truncate pr-2">{u.name}</h3>
              </div>

              <div className="text-right shrink-0">
                <div className="text-2xl sm:text-3xl font-black font-mono text-[#0F172A]">
                  {u.total.toFixed(1)}
                </div>
                <div className="text-[10px] sm:text-[11px] font-mono text-slate-500 mt-1">
                  95% CI: [{u.ci_low.toFixed(1)}-{u.ci_high.toFixed(1)}]
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 4. Regional Country Distribution */}
      <div className="mb-24">
        <div className="mb-8 border-b border-slate-200/60 pb-4">
          <span className="text-[10px] font-bold text-slate-400 tracking-[0.2em] uppercase mb-1 block">{lang === "EN" ? "Demographics" : lang === "RU" ? "Демография" : "Demografiya"}</span>
          <h2 className="text-3xl font-black text-[#0F172A] tracking-tight">{lang === "EN" ? "Regional Coverage" : lang === "RU" ? "Охват регионов" : "Hududlar Qamrovi"}</h2>
        </div>
        
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {COUNTRY_STATS.map((c) => (
            <div key={c.country} className="p-6 bg-white border border-slate-200 hover:border-[#1E3A8A] hover:shadow-lg transition-all">
              <div className="flex items-center justify-between mb-6">
                <CountryBadge country={c.country} size="lg" />
                <span className="text-2xl font-mono font-light text-[#0F172A]">
                  {c.count} <span className="text-[10px] text-slate-400 uppercase font-sans tracking-widest font-bold">{lang === "EN" ? "HEIs" : lang === "RU" ? "ВУЗы" : "OTM"}</span>
                </span>
              </div>
              <h3 className="font-black text-lg text-[#0F172A] mb-4">{c.country}</h3>
              <div className="space-y-2 text-xs font-mono text-slate-600">
                <div className="flex justify-between border-b border-dashed border-slate-200 pb-1.5">
                  <span className="font-sans font-medium text-slate-500">{lang === "EN" ? "Average" : lang === "RU" ? "В среднем" : "O'rtacha"}</span>
                  <span className="font-bold text-[#0F172A]">{c.avg.toFixed(1)}</span>
                </div>
                <div className="flex justify-between border-b border-dashed border-slate-200 pb-1.5">
                  <span className="font-sans font-medium text-slate-500">{lang === "EN" ? "Median" : lang === "RU" ? "Медиана" : "Median"}</span>
                  <span className="font-bold text-[#0F172A]">{c.med.toFixed(1)}</span>
                </div>
                <div className="flex justify-between pt-0.5">
                  <span className="font-sans font-medium text-slate-500">{lang === "EN" ? "Max" : lang === "RU" ? "Макс." : "Maksimal"}</span>
                  <span className="font-bold text-[#0D9488]">{c.max.toFixed(1)}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 5. 5 Pillars Section (Dark Timurid Theme) */}
      <div className="p-10 lg:p-14 bg-[#0A192F] text-white relative overflow-hidden">
        {/* Abstract ornament */}
        <div className="absolute -top-24 -right-24 text-white/5 pointer-events-none">
          <svg width="400" height="400" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 2L15 9H22L16 14L18 21L12 17L6 21L8 14L2 9H9L12 2Z" />
          </svg>
        </div>

        <div className="max-w-3xl mb-12 relative z-10">
          <span className="text-[10px] font-bold tracking-[0.2em] uppercase text-[#0D9488] block mb-2">{lang === "EN" ? "Methodology" : lang === "RU" ? "Методология" : "Metodologiya"}</span>
          <h2 className="text-3xl sm:text-4xl font-black text-white leading-tight">
            {t.methodology.fivePillarsTitle}
          </h2>
          <p className="text-sm text-slate-400 mt-4 leading-relaxed">
            {t.methodology.fivePillarsDesc}
          </p>
        </div>

        <div className="grid md:grid-cols-5 gap-4 relative z-10">
          {PILLARS.map((p) => {
            const chartData = [
              { name: 'Nominal', value: p.nominal, color: p.color },
              { name: 'Qolgan', value: 100 - p.nominal, color: 'rgba(255,255,255,0.05)' }
            ];
            
            return (
              <div key={p.id} className="p-5 bg-white/[0.03] border border-white/10 hover:bg-white/[0.06] transition-colors flex flex-col justify-between group">
                <div>
                  <div className="flex items-center justify-between mb-5">
                    <span className="font-mono text-2xl font-black text-white/20 group-hover:text-[#0D9488] transition-colors">{p.id}</span>
                    <div className="w-10 h-10">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={chartData}
                            innerRadius="65%"
                            outerRadius="100%"
                            dataKey="value"
                            startAngle={90}
                            endAngle={-270}
                            stroke="none"
                            isAnimationActive={false}
                          >
                            {chartData.map((entry, index) => (
                              <Cell key={`cell-${index}`} fill={entry.color} />
                            ))}
                          </Pie>
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                  <h4 className="font-bold text-[13px] text-white mb-2 leading-snug">
                    {lang === "EN" ? p.name_en : lang === "RU" ? p.name_ru : p.name_uz}
                  </h4>
                  <p className="text-[11px] text-slate-400 leading-relaxed mb-6">
                    {lang === "EN" ? p.full_en : lang === "RU" ? p.full_ru : p.full_uz}
                  </p>
                </div>
                <div className="pt-4 border-t border-white/10 flex items-center justify-between font-mono text-[10px]">
                  <span className="text-slate-500 uppercase tracking-widest">{lang === "EN" ? "Nominal" : lang === "RU" ? "Номинал" : "Nominal"}</span>
                  <span className="text-white font-bold text-[12px]">{p.nominal}%</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}


// ─────────────────────────────────────────────────────────────────────────────
// 2. RANKINGS PAGE
// ─────────────────────────────────────────────────────────────────────────────
function RankingsPage() {
  const { go, t, lang, pinned, togglePin, clearPins, searchQuery, setSearchQuery } = useApp();
  const [selectedCountry, setSelectedCountry] = useState<string>("ALL");
  const [sortField, setSortField] = useState<string>("total");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [pageNumber, setPageNumber] = useState<number>(1);
  const [expandedRowId, setExpandedRowId] = useState<string | null>(null);
  const pageSize = 25;

  const countries = useMemo(() => ["ALL", ...COUNTRY_STATS.map(c => c.country)], []);

  const filteredUnis = useMemo(() => {
    return UNIVERSITIES.filter((u) => {
      const matchCountry = selectedCountry === "ALL" || u.country === selectedCountry;
      const matchQuery =
        !searchQuery ||
        u.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        u.short.toLowerCase().includes(searchQuery.toLowerCase()) ||
        u.id.toLowerCase().includes(searchQuery.toLowerCase());
      return matchCountry && matchQuery;
    }).sort((a, b) => {
      let va: number = a.total;
      let vb: number = b.total;

      if (sortField === "total") {
        va = a.totalPrecise;
        vb = b.totalPrecise;
      } else {
        const pIdx = PILLARS.findIndex(p => p.id === sortField);
        if (pIdx !== -1) {
          va = a.praw[pIdx];
          vb = b.praw[pIdx];
        }
      }

      return sortOrder === "desc" ? vb - va : va - vb;
    });
  }, [selectedCountry, searchQuery, sortField, sortOrder]);

  const totalPages = Math.ceil(filteredUnis.length / pageSize);
  const pagedUnis = useMemo(() => {
    const start = (pageNumber - 1) * pageSize;
    return filteredUnis.slice(start, start + pageSize);
  }, [filteredUnis, pageNumber]);

  const paginationItems = useMemo(() => {
    const pages: (number | string)[] = [];
    for (let i = 1; i <= totalPages; i++) {
      if (i === 1 || i === totalPages || (i >= pageNumber - 1 && i <= pageNumber + 1)) {
        pages.push(i);
      } else if (pages[pages.length - 1] !== '...') {
        pages.push('...');
      }
    }
    return pages;
  }, [totalPages, pageNumber]);

  const handleSort = (field: string) => {
    if (sortField === field) {
      setSortOrder(sortOrder === "desc" ? "asc" : "desc");
    } else {
      setSortField(field);
      setSortOrder("desc");
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12">
      <PageHeader
        tag={lang === "UZ" ? "Tasdiqlangan natijalar" : lang === "RU" ? "Подтвержденные результаты" : "Verified Results"}
        title={t.rankings.title}
        sub={t.rankings.subtitle}
      />

      {/* Pinned Comparison Drawer if any pinned */}
      {pinned.length > 0 && (
        <div className="mb-6 p-4 rounded-2xl bg-[#EFF6FF] border border-[#BFDBFE] flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Pin size={16} className="text-[#2563EB] fill-[#2563EB]" />
            <span className="text-xs font-bold text-[#1E40AF]">
              {lang === "EN" ? `Selected for comparison (${pinned.length}):` : lang === "RU" ? `Выбрано для сравнения (${pinned.length}):` : `Taqqoslash uchun tanlangan (${pinned.length} ta):`}
            </span>
            <div className="flex flex-wrap gap-1.5">
              {pinned.map((id) => {
                const u = UNIVERSITIES.find((x) => x.id === id);
                return (
                  <span key={id} title={u?.name || id} className="text-xs font-bold px-2 py-0.5 rounded-md bg-white text-[#2563EB] border border-[#DBEAFE] flex items-center gap-1 max-w-full">
                    {u?.short || id}
                    {u?.name && <span className="hidden md:inline font-medium text-slate-500 truncate max-w-[220px]">{u.name}</span>}
                    <button onClick={() => togglePin(id)} className="hover:text-red-500 cursor-pointer">×</button>
                  </span>
                );
              })}
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button onClick={clearPins} className="text-xs text-red-500 hover:text-red-700 hover:underline cursor-pointer whitespace-nowrap">
              {lang === "EN" ? "Clear all" : lang === "RU" ? "Очистить все" : "Barchasini tozalash"}
            </button>
            <button
              onClick={() => go("compare")}
              className="text-xs font-bold px-3 py-1.5 rounded-lg bg-[#2563EB] text-white hover:bg-[#1D4ED8] cursor-pointer flex items-center gap-1.5 whitespace-nowrap"
            >
              <GitCompare size={14} />
              {lang === "EN" ? "View comparison charts" : lang === "RU" ? "Открыть графики сравнения" : "Taqqoslash grafiklarini ko'rish"}
            </button>
          </div>
        </div>
      )}

      {/* Filter & Search Bar */}
      <div className="p-4 rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-6 flex flex-col md:flex-row items-center justify-between gap-4">
        {/* Country Pills */}
        <div className="flex items-center gap-1.5 overflow-x-auto w-full md:w-auto pb-2 md:pb-0">
          {countries.map((c) => (
            <button
              key={c}
              onClick={() => {
                setSelectedCountry(c);
                setPageNumber(1);
              }}
              className={`text-xs font-bold px-3 py-1.5 rounded-xl transition-all whitespace-nowrap cursor-pointer ${
                selectedCountry === c
                  ? "bg-[#EFF6FF] text-[#2563EB] border border-[#BFDBFE]"
                  : "bg-[#F1F5F9] text-[#64748B] hover:text-[#0F172A] border border-transparent"
              }`}
            >
              {c === "ALL" ? t.rankings.filterAllCountries : `${FLAG_MAP[c]} ${c}`}
            </button>
          ))}
        </div>

        {/* Search Box */}
        <div className="relative w-full md:w-80">
          <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setPageNumber(1);
            }}
            placeholder={t.rankings.searchPlaceholder}
            className="w-full pl-9 pr-4 py-2 text-sm rounded-xl bg-[#F8FAFC] border border-[rgba(15,23,42,0.09)] focus:outline-none focus:border-[#2563EB] focus:bg-white transition-all"
          />
          {searchQuery && (
            <button onClick={() => setSearchQuery("")} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600">
              <X size={14} />
            </button>
          )}
        </div>
      </div>

      {/* Main Rankings Table */}
      <div className="overflow-hidden rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-6">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-[#F8FAFC] border-b border-slate-200/50 text-[11px] font-extrabold text-[#64748B] uppercase tracking-wider select-none">
                <th className="py-3.5 px-4 w-16 text-center cursor-pointer" onClick={() => handleSort("total")}>
                  <div className="flex items-center justify-center gap-1">
                    {t.rankings.colRank}
                    <ArrowUpDown size={12} />
                  </div>
                </th>
                <th className="py-3.5 px-4">{t.rankings.colUni}</th>
                <th className="py-3.5 px-4">{t.rankings.colCountry}</th>
                <th className="py-3.5 px-4 cursor-pointer text-right" onClick={() => handleSort("total")}>
                  <div className="flex items-center justify-end gap-1 text-[#0F172A]">
                    {t.rankings.colTotal}
                    <ArrowUpDown size={12} />
                  </div>
                </th>
                {PILLARS.map((p) => (
                  <th key={p.id} className="py-3.5 px-4 cursor-pointer text-center hidden md:table-cell" onClick={() => handleSort(p.id)}>
                    {lang === 'UZ' ? p.name_uz : lang === 'RU' ? p.name_ru : p.name_en} ({p.nominal})
                  </th>
                ))}
                <th className="py-3.5 px-4 text-center w-24">{t.rankings.colAction}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/50 text-xs">
              {pagedUnis.map((u) => {
                const isPinned = pinned.includes(u.id);
                return (
                  <React.Fragment key={u.id}>
                  <tr
                    onClick={(e) => {
                      if ((e.target as HTMLElement).closest('button') || (e.target as HTMLElement).closest('a')) return;
                      setExpandedRowId(expandedRowId === u.id ? null : u.id);
                    }}
                    className={`hover:bg-[#F8FAFC] transition-colors cursor-pointer md:cursor-default ${isPinned ? "bg-blue-50/40" : ""}`}
                  >
                    <td className="py-3 px-4 text-center">
                      <span className={`inline-flex items-center justify-center w-8 font-mono ${
                        u.rank === 1 ? "text-amber-500 font-black text-base" :
                        u.rank === 2 ? "text-slate-400 font-black text-base" :
                        u.rank === 3 ? "text-amber-700/70 font-black text-base" :
                        u.rank <= 10 ? "text-[#0F172A] font-bold text-sm" :
                        "text-slate-400 font-semibold text-sm"
                      }`}>
                        {u.rank}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-3">
                        <UniLogo
                          uni={u}
                          letters={4}
                          imgClassName="w-8 h-8 object-contain bg-white rounded-md border border-slate-100 p-0.5"
                          fallbackClassName="w-8 h-8 flex items-center justify-center bg-slate-100 rounded-md border border-slate-200 text-slate-400 font-bold text-[10px]"
                        />
                        <div>
                          <button
                            onClick={() => go("university", u.slug)}
                            className="font-bold text-sm text-[#0F172A] hover:text-[#2563EB] text-left transition-colors cursor-pointer block"
                          >
                            {u.name}
                          </button>
                      <div className="flex items-center gap-2 text-[11px] text-[#64748B] mt-0.5">
                        <span className="font-semibold px-1.5 py-0.2 rounded bg-slate-100 text-slate-700">{u.short}</span>
                        <span>·</span>
                        <span className="font-mono text-slate-400">ROR: {u.id}</span>

                      </div>
                      </div>
                      </div>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap text-[#0F172A] font-medium">
                      <span>{FLAG_MAP[u.country]} {u.country}</span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <span className="font-mono font-black text-base text-[#0F172A]">{u.total.toFixed(1)}</span>
                      <div className="font-mono text-[10px] text-slate-400 font-medium">
                        [{u.ci_low.toFixed(1)}–{u.ci_high.toFixed(1)}]
                      </div>
                    </td>
                    {PILLARS.map((p, idx) => (
                      <td key={p.id} className="py-3 px-4 text-center font-mono font-bold text-slate-700 hidden md:table-cell">
                        {(u.praw?.[idx] || 0).toFixed(1)}
                      </td>
                    ))}
                    <td className="py-3 px-4 text-center">
                      <div className="flex items-center justify-center gap-1">
                        <button
                          onClick={() => togglePin(u.id)}
                          title={isPinned ? t.rankings.unpin : t.rankings.pinCompare}
                          className={`p-1.5 rounded-lg border transition-all cursor-pointer ${
                            isPinned
                              ? "bg-[#2563EB] text-white border-[#2563EB]"
                              : "bg-white text-slate-400 border-slate-200 hover:text-[#0F172A]"
                          }`}
                        >
                          <Pin size={13} className={isPinned ? "fill-white" : ""} />
                        </button>
                        <button
                          onClick={() => go("university", u.slug)}
                          title={t.rankings.viewProfile}
                          className="p-1.5 rounded-lg bg-slate-100 text-slate-600 hover:bg-[#2563EB] hover:text-white transition-all cursor-pointer"
                        >
                          <ChevronRight size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                  
                  {/* Expanded Accordion Row for Mobile */}
                  {expandedRowId === u.id && (
                    <tr className="md:hidden bg-slate-50 border-b border-slate-200/50">
                      <td colSpan={5} className="py-3 px-4">
                        <div className="grid grid-cols-2 gap-4 text-xs">
                          {PILLARS.map((p, idx) => (
                            <div key={p.id} className="flex flex-col gap-1 border-b border-slate-200/50 pb-2">
                              <span className="text-slate-500 font-semibold uppercase tracking-wider text-[10px]">
                                {lang === 'UZ' ? p.name_uz : lang === 'RU' ? p.name_ru : p.name_en} ({p.nominal})
                              </span>
                              <span className="font-mono font-bold text-[#0F172A]">{(u.praw?.[idx] || 0).toFixed(1)}</span>
                            </div>
                          ))}
                        </div>
                      </td>
                    </tr>
                  )}
                  </React.Fragment>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Pagination bar */}
        <div className="p-4 border-t border-[rgba(15,23,42,0.06)] bg-[#F8FAFC] flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-[#64748B]">
          <div>
            {t.rankings.showing} <span className="font-bold text-[#0F172A]">{filteredUnis.length === 0 ? 0 : (pageNumber - 1) * pageSize + 1}–{Math.min(pageNumber * pageSize, filteredUnis.length)}</span> {t.rankings.outOf} <span className="font-bold text-[#0F172A]">{filteredUnis.length}</span>
          </div>
          <div className="flex items-center gap-1">
            <button
              disabled={pageNumber === 1}
              onClick={() => setPageNumber(pageNumber - 1)}
              className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 disabled:opacity-40 font-bold hover:bg-slate-50 cursor-pointer"
            >
              {lang === "UZ" ? "Oldingi" : lang === "RU" ? "Предыдущая" : "Previous"}
            </button>
            {paginationItems.map((p, idx) => typeof p !== "number" ? (
              <span key={`gap-${idx}`} className="w-8 h-8 inline-flex items-center justify-center text-slate-400">…</span>
            ) : (
              <button
                key={p}
                onClick={() => setPageNumber(p)}
                className={`w-8 h-8 rounded-lg font-bold transition-all cursor-pointer ${
                  pageNumber === p
                    ? "bg-[#2563EB] text-white"
                    : "bg-white border border-slate-200 text-slate-600 hover:bg-slate-50"
                }`}
              >
                {p}
              </button>
            ))}
            <button
              disabled={pageNumber === totalPages}
              onClick={() => setPageNumber(pageNumber + 1)}
              className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 disabled:opacity-40 font-bold hover:bg-slate-50 cursor-pointer"
            >
              {lang === "UZ" ? "Keyingi" : lang === "RU" ? "Следующая" : "Next"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// 3. UNIVERSITY PROFILE PAGE
// ─────────────────────────────────────────────────────────────────────────────
// ─────────────────────────────────────────────────────────────────────────────
// UNI META (Quick Facts from UNIVERSITIES data)
// ─────────────────────────────────────────────────────────────────────────────
const uniMeta: Record<string, { city?: string; founded?: number }> = 
  Object.fromEntries(
    UNIVERSITIES.map(u => [u.id, {
      city: u.city || undefined,
      founded: u.founded || undefined,
    }])
  );

const CustomRadarTick = (props: any) => {
  const { x, y, payload, textAnchor } = props;
  const words = payload.value.split(" ");
  
  let firstLine = payload.value;
  let secondLine = "";
  if (words.length > 1) {
    if (words.length === 2) {
      firstLine = words[0];
      secondLine = words[1];
    } else {
      const mid = Math.ceil(words.length / 2);
      firstLine = words.slice(0, mid).join(" ");
      secondLine = words.slice(mid).join(" ");
    }
  }

  return (
    <text x={x} y={y} textAnchor={textAnchor} fill="#64748B" fontSize={10} fontWeight={600}>
      <tspan x={x} dy={0}>{firstLine}</tspan>
      {secondLine && <tspan x={x} dy={14}>{secondLine}</tspan>}
    </text>
  );
};

const CustomRadarDot = (props: any) => {
  const { cx, cy, index } = props;
  const color = PILLAR_COLORS[index % 5] || "#2563EB";
  return (
    <circle cx={cx} cy={cy} r={5} fill={color} stroke="#fff" strokeWidth={1.5} />
  );
};

function UniversityProfilePage() {
  const { selectedUniSlug, go, t, lang } = useApp();
  const uni = useMemo(() => {
    return UNIVERSITIES.find((u) => u.slug === selectedUniSlug || u.id === selectedUniSlug) || UNIVERSITIES[0];
  }, [selectedUniSlug]);

  const [tableFilter, setTableFilter] = useState<string>("All");
  const [isGeneratingPdf, setIsGeneratingPdf] = useState(false);
  const [pdfError, setPdfError] = useState<string>("");

  const generatePDF = async () => {
    try {
      setIsGeneratingPdf(true);
      setPdfError("");
      const url = `${import.meta.env.BASE_URL}reports/${lang.toLowerCase()}/${uni.id}.pdf`;
      
      // Check if file exists by fetching headers
      const response = await fetch(url, { method: 'HEAD' });
      if (!response.ok) {
        throw new Error(lang === "EN" ? "The PDF report has not been generated yet." : lang === "RU" ? "PDF-отчёт ещё не сформирован." : "PDF hisobot hali shakllantirilmagan.");
      }
      
      const link = document.createElement('a');
      link.href = url;
      link.download = `CA-IT_Rank_${uni.short || uni.id}_${lang}.pdf`;
      link.target = '_blank';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err: any) {
      console.error("Failed to download PDF", err);
      setPdfError(err?.message || String(err));
    } finally {
      setIsGeneratingPdf(false);
    }
  };

  // Mintaqa o'rtachasi — reytingdagi barcha universitetlar; davlat o'rtachasi — shu davlatdagi universitetlar (0–100 %)
  const avgPillars = (list: University[]) =>
    PILLARS.map((_, i) => list.reduce((sum, u) => sum + (u.p[i] || 0), 0) / (list.length || 1));
  const regionAvg = useMemo(() => avgPillars(UNIVERSITIES), []);
  const countryPeers = useMemo(() => UNIVERSITIES.filter(u => u.countryCode === uni.countryCode), [uni.countryCode]);
  const countryAvg = useMemo(() => avgPillars(countryPeers), [countryPeers]);

  const regionLabel = `${t.university.compareRegion || "Mintaqa o'rtachasi"} (${UNIVERSITIES.length})`;
  const countryLabel = `${t.university.compareCountry || "Davlat o'rtachasi"} — ${uni.countryCode} (${countryPeers.length})`;

  const radarData = useMemo(() => {
    return PILLARS.map((_, i) => ({
      pillar: t.university.radarPillars[i],
      value: uni.p[i],
      region: Number(regionAvg[i].toFixed(1)),
      country: Number(countryAvg[i].toFixed(1)),
      full: 100,
    }));
  }, [uni, regionAvg, countryAvg, t]);

  const donutData = useMemo(() => {
    return [
      { name: t.university.radarPillars[0], value: uni.praw[0], fill: PILLAR_COLORS[0] },
      { name: t.university.radarPillars[1], value: uni.praw[1], fill: PILLAR_COLORS[1] },
      { name: t.university.radarPillars[2], value: uni.praw[2], fill: PILLAR_COLORS[2] },
      { name: t.university.radarPillars[3], value: uni.praw[3], fill: PILLAR_COLORS[3] },
      { name: t.university.radarPillars[4], value: uni.praw[4], fill: PILLAR_COLORS[4] },
    ].filter(d => d.value > 0);
  }, [uni, t]);

  const filteredIndicators = useMemo(() => {
    if (tableFilter === "All") return INDICATORS;
    return INDICATORS.filter(ind => ind.pillar === tableFilter);
  }, [tableFilter]);

  const meta = uniMeta[uni.id] || {};
  // Tezkor qatorda faqat ochiq manbalardan o'lchanadigan ko'rsatkichlar; talabalar, PO' va IT dasturlar
  // soni alohida <UniFacts> blokida manbasi bilan ko'rsatiladi (ball hisobiga kirmaydi).
  const oaShare = uni.metrics.PALL > 0 ? (uni.metrics.P_OA / uni.metrics.PALL) * 100 : null;
  const quickFacts = [
    { id: 'city', icon: <MapPin size={16} />, label: t.university.qfCity || "Shahar", value: meta.city, state: meta.city ? 'verified' : 'empty' },
    { id: 'founded', icon: <Calendar size={16} />, label: t.university.qfFounded || "Tashkil etilgan", value: meta.founded, state: meta.founded ? 'verified' : 'empty' },
    { id: 'pall', icon: <FileText size={16} />, label: t.university.qfPall || "IT nashrlar (2021\u20132025)", value: uni.metrics.PALL ? uni.metrics.PALL.toLocaleString('en-US').replace(/,/g, '\u00A0') : null, state: uni.metrics.PALL ? 'verified' : 'empty' },
    { id: 'cits', icon: <Quote size={16} />, label: t.university.qfCits || "Iqtiboslar", value: uni.metrics.C ? uni.metrics.C.toLocaleString('en-US').replace(/,/g, '\u00A0') : null, state: uni.metrics.C ? 'verified' : 'empty' },
    { id: 'oa', icon: <Unlock size={16} />, label: t.university.qfOa || "Ochiq kirish ulushi", value: oaShare !== null ? `${oaShare.toFixed(1)}%` : null, state: oaShare !== null ? 'verified' : 'empty' },
  ].filter(q => q.state !== 'empty');
  
  const allEmpty = quickFacts.length === 0;

  const countryUnis = UNIVERSITIES.filter(u => u.countryCode === uni.countryCode).sort((a, b) => a.rank - b.rank);
  const countryRank = countryUnis.findIndex(u => u.id === uni.id) + 1;


  const timelineSteps = [
    { title: t.university.vpStep1 || "Dastlabki ma'lumotlar integratsiyasi", date: "2026-09-01", status: "completed", desc: t.university.vpStep1Desc },
    { title: t.university.vpStep2 || "Avtomatik dastlabki tahlil", date: "2026-09-10", status: "completed", desc: t.university.vpStep2Desc },
    { title: t.university.vpStep3 || "Ekspertizadan o'tkazish", date: "2026-09-15", status: "current", desc: t.university.vpStep3Desc },
    { title: t.university.vpStep4 || "Ochiq muhokama davri", date: "2026-09-20", status: "upcoming", desc: t.university.vpStep4Desc },
    { title: t.university.vpStep5 || "Yakuniy tasdiqlash va nashr", date: "2026-09-25", status: "upcoming", desc: t.university.vpStep5Desc },
  ];

  return (
    <TooltipPrimitive.Provider>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12">
        <div className="flex flex-wrap justify-between items-center gap-4 mb-6">
          <button
            onClick={() => go("rankings")}
            className="inline-flex items-center gap-1.5 text-xs font-bold text-[#64748B] hover:text-[#0F172A] cursor-pointer"
          >
            <ChevronLeft size={16} />
            {t.university.backToRankings}
          </button>
          
          <button
            onClick={generatePDF}
            disabled={isGeneratingPdf}
            className="inline-flex items-center gap-2 px-4 py-2 bg-[#2563EB] text-white rounded-xl text-xs font-bold shadow hover:bg-[#1D4ED8] transition-colors disabled:opacity-50 cursor-pointer"
          >
            {isGeneratingPdf ? (
              <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
            ) : (
              <FileText size={14} />
            )}
            {isGeneratingPdf ? (lang === "UZ" ? "Tayyorlanmoqda..." : lang === "RU" ? "Генерация..." : "Generating...") : (t.university.report || "Report (PDF)")}
          </button>
          {pdfError && <p className="w-full text-right text-xs font-semibold text-red-600">{pdfError}</p>}
        </div>

        <div className="p-6 sm:p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-6">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
            <div className="flex items-start gap-5">
              <div className="relative flex items-center justify-center shrink-0 min-w-[80px] h-24 bg-white rounded-2xl shadow-sm border border-slate-100 overflow-hidden px-2">
                <UniLogo
                  uni={uni}
                  letters={4}
                  imgClassName="w-full h-full object-contain p-2"
                  fallbackClassName="absolute inset-0 flex items-center justify-center bg-slate-700 text-white text-2xl font-black shadow-inner"
                />
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2 mb-1">
                  <span 
                    className="text-[9px] font-bold px-1.5 py-0.5 rounded-md text-white uppercase tracking-wider"
                    style={{ backgroundColor: COUNTRY_COLORS[uni.countryCode] || "#94A3B8" }}
                  >
                    {FLAG_MAP[uni.countryCode]} {uni.countryCode}
                  </span>
                  
                  <span className="text-xs px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-600 font-mono">
                    ROR: {uni.id}
                  </span>
                </div>
                <h1 className="text-2xl sm:text-3xl font-extrabold text-[#0F172A] tracking-tight">{uni.name}</h1>
                <p className="text-xs text-[#64748B] mt-1 font-semibold">{t.university.short}: {uni.short}</p>
              </div>
            </div>

            <div className="flex items-center gap-4 bg-[#F8FAFC] p-4 rounded-2xl border border-slate-100 shrink-0">
              <div className="text-center px-4 border-r border-slate-200">
                <p className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">{t.university.rankInRegion || "Mintaqaviy o'rin"}</p>
                <p className="text-3xl font-black text-[#0F172A] mt-0.5">#{uni.rank}</p>
              </div>
              <div className="text-center px-4 border-r border-slate-200">
                <p className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">{t.university.rankInCountry || t.university.countryRank}</p>
                <p className="text-3xl font-black text-[#0F172A] mt-0.5">#{countryRank}</p>
              </div>
              <div className="text-center px-4">
                <p className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">{t.university.overallScore}</p>
                <p className="text-3xl font-black text-[#2563EB] mt-0.5">{uni.total.toFixed(1)}</p>
                <p className="text-[10px] text-slate-500 font-medium">CI: [{uni.ci_low.toFixed(1)} - {uni.ci_high.toFixed(1)}]</p>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-6 border-t border-slate-100">
            {allEmpty ? (
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-400">
                <Info size={16} />
                {t.university.notEnteredAll || "Bu ma'lumotlar hali to'ldirilmagan"}
              </div>
            ) : (
              <div className="flex flex-wrap gap-4 items-center">
                {quickFacts.map((qf, idx) => (
                  <div key={idx} className="flex items-center gap-1.5 text-sm">
                    <span className="text-slate-400">{qf.icon}</span>
                    <span className="font-semibold text-slate-600">{qf.label}:</span>
                    {qf.state === 'empty' ? (
                      <TooltipPrimitive.Root>
                        <TooltipPrimitive.Trigger asChild>
                          <span className="text-slate-300 font-black cursor-help">-</span>
                        </TooltipPrimitive.Trigger>
                        <TooltipPrimitive.Portal>
                          <TooltipPrimitive.Content className="z-50 bg-slate-800 text-white text-xs font-bold px-2.5 py-1.5 rounded-lg shadow-xl" sideOffset={5}>
                            {t.university.notEntered || "Hali kiritilmagan"}
                            <TooltipPrimitive.Arrow className="fill-slate-800" />
                          </TooltipPrimitive.Content>
                        </TooltipPrimitive.Portal>
                      </TooltipPrimitive.Root>
                    ) : qf.state === 'verified' ? (
                      <div className="flex items-center gap-1">
                        <span className="font-bold text-[#0F172A]">{qf.value}</span>
                        <CheckCircle2 size={14} className="text-emerald-500" />
                      </div>
                    ) : (
                      <div className="flex items-center gap-1">
                        <span className="font-bold text-[#0F172A]">{qf.value}</span>
                        <Clock size={14} className="text-amber-500" />
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <UniFacts uniId={uni.id} lang={lang as any} />

          <div className="mt-6 pt-6 border-t border-slate-100 flex flex-wrap items-center gap-3">
            {uni.domain && (
              <a
                href={`https://${uni.domain}`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-bold px-3 py-1.5 rounded-xl bg-slate-100 text-slate-700 hover:bg-slate-200"
              >
                <Globe size={14} />
                {uni.domain}
                <ExternalLink size={12} />
              </a>
            )}
            {uni.openalex && <a
              href={`https://openalex.org/${uni.openalex}`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-xs font-bold px-3 py-1.5 rounded-xl bg-[#EFF6FF] text-[#2563EB] hover:bg-[#DBEAFE]"
            >
              <Database size={14} />
              {t.university.openAlexLink || "OpenAlex Profil"}
              <ExternalLink size={12} />
            </a>}
            <a
              href={`https://ror.org/${uni.id}`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-xs font-bold px-3 py-1.5 rounded-xl bg-slate-100 text-slate-700 hover:bg-slate-200"
            >
              <Award size={14} />
              {t.university.rorLink || "ROR Reyestri"}
              <ExternalLink size={12} />
            </a>
          </div>
        </div>

        <Tabs.Root defaultValue="overview" className="w-full">
          <Tabs.List className="flex overflow-x-auto border-b border-slate-200 mb-8 hide-scrollbar">
            <Tabs.Trigger 
              value="overview"
              className="px-6 py-3.5 text-sm font-extrabold text-slate-500 border-b-2 border-transparent data-[state=active]:border-[#2563EB] data-[state=active]:text-[#0F172A] hover:text-[#0F172A] transition-all"
            >
              {t.university.overviewTab || "Umumiy ko'rinish"}
            </Tabs.Trigger>
            <Tabs.Trigger 
              value="research"
              className="px-6 py-3.5 text-sm font-extrabold text-slate-500 border-b-2 border-transparent data-[state=active]:border-[#2563EB] data-[state=active]:text-[#0F172A] hover:text-[#0F172A] transition-all"
            >
              {t.university.researchTab || "Ilmiy tadqiqotlar"}
            </Tabs.Trigger>
            <Tabs.Trigger 
              value="evidence"
              className="px-6 py-3.5 text-sm font-extrabold text-slate-500 border-b-2 border-transparent data-[state=active]:border-[#2563EB] data-[state=active]:text-[#0F172A] hover:text-[#0F172A] transition-all"
            >
              {t.university.evidenceTab || "Tasdiqlash jarayoni"}
            </Tabs.Trigger>
          </Tabs.List>

          <Tabs.Content value="overview" className="outline-none">
            <div className="grid lg:grid-cols-3 gap-6 mb-8">
              <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col">
                <h3 className="text-lg font-extrabold text-[#0F172A] mb-1 flex items-center gap-2">
                  <BarChart2 size={18} className="text-[#F59E0B]" />
                  {t.university.scoreFormation || 'Ballarning Shakllanishi'}
                </h3>
                <p className="text-[11px] font-bold text-slate-400 uppercase tracking-widest mb-4">
                  {t.university.donutDesc || "Umumiy balning tarkibi"}
                </p>
                <div className="h-72 w-full relative">
                  <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                    <span className="text-3xl font-black text-[#0F172A]">{uni.total.toFixed(1)}</span>
                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mt-1">{t.university.overallScore || 'Umumiy Ball'}</span>
                  </div>
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={donutData}
                        cx="50%"
                        cy="50%"
                        innerRadius="60%"
                        outerRadius="80%"
                        paddingAngle={5}
                        dataKey="value"
                        stroke="none"
                      >
                        {donutData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.fill} />
                        ))}
                      </Pie>
                      <Tooltip content={<CustomTooltip />} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>
              
              <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-extrabold text-[#0F172A] flex items-center gap-2">
                    <Activity size={18} className="text-[#2563EB]" />
                    {t.university.radarTitle}
                  </h3>
                </div>
                <div className="h-72 w-full mt-2">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                      <PolarGrid stroke="#E2E8F0" />
                      <PolarAngleAxis dataKey="pillar" tick={<CustomRadarTick />} />
                      <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 9 }} />
                      <Radar name={regionLabel} dataKey="region" stroke="#94A3B8" strokeDasharray="4 3" fill="#94A3B8" fillOpacity={0.06} />
                      <Radar name={countryLabel} dataKey="country" stroke="#D97706" strokeDasharray="2 2" fill="#D97706" fillOpacity={0.06} />
                      <Radar name={uni.short} dataKey="value" stroke="#2563EB" strokeWidth={2} dot={<CustomRadarDot />} fill="#2563EB" fillOpacity={0.15} />
                      <Tooltip content={<CustomTooltip />} />
                      <Legend wrapperStyle={{ fontSize: 11, marginTop: 10 }} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
                <h3 className="text-lg font-extrabold text-[#0F172A] mb-1 flex items-center gap-2">
                  <Layers size={18} className="text-[#14B8A6]" />
                  {t.university.pillarBreakdown}
                </h3>
                <p className="text-[11px] font-bold text-slate-400 uppercase tracking-widest mb-4">
                  {t.university.barDesc || "Har bir ustunning o'z ichidagi samaradorligi"}
                </p>
                <div className="flex flex-col gap-3.5">
                  {PILLARS.map((p, idx) => {
                    const rawScore = uni.praw[idx];
                    const pct = uni.p[idx];
                    return (
                      <div key={p.id} className="p-3 rounded-xl bg-[#F8FAFC] border border-slate-100">
                        <div className="flex items-center justify-between text-xs mb-1.5">
                          <span className="font-bold text-[#0F172A]">
                            {t.university.pillarLabel || "Ustun"} {p.id}: {p[('name_' + lang.toLowerCase()) as keyof typeof p] as string}
                          </span>
                          <span className="font-extrabold" style={{ color: p.color }}>
                            {(rawScore || 0).toFixed(1)} {t.university.scoreUnit || "ball"} ({(pct || 0).toFixed(0)}%)
                          </span>
                        </div>
                        <div className="w-full h-2 bg-slate-200 rounded-full overflow-hidden">
                          <div
                            className="h-full rounded-full transition-all"
                            style={{ width: `${Math.min(pct, 100)}%`, background: p.color }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            <UniMap
              name={uni.name}
              shortName={uni.short}
              city={uni.city || meta.city}
              countryCode={uni.countryCode}
              lang={lang as any}
              uniId={uni.id}
              onOpen={(slug) => go("university", slug)}
            />

            <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-6 gap-4">
                <h3 className="text-lg font-extrabold text-[#0F172A] flex items-center gap-2">
                  <FileText size={18} className="text-[#7C3AED]" />
                  {t.university.indicatorBreakdown}
                </h3>
                <div className="flex flex-wrap bg-slate-100 rounded-xl p-1 gap-1">
                  <button
                    onClick={() => setTableFilter("All")}
                    className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${tableFilter === "All" ? "bg-white text-[#0F172A] shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
                  >
                    {t.university.filterAll || "Barchasi"}
                  </button>
                  {["I", "II", "III", "IV", "V"].map(pillar => (
                    <button
                      key={pillar}
                      onClick={() => setTableFilter(pillar)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${tableFilter === pillar ? "bg-white text-[#0F172A] shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
                    >
                      {pillar}
                    </button>
                  ))}
                </div>
              </div>
              
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="bg-[#F8FAFC] border-y border-slate-200 text-[#64748B] font-extrabold uppercase text-[10px]">
                      <th className="py-2.5 px-3">#</th>
                      <th className="py-2.5 px-3">{t.university.colIndicator}</th>
                      <th className="py-2.5 px-3 text-center">{t.university.colMax}</th>
                      <th className="py-2.5 px-3 text-right">{t.university.colAchieved}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {PILLARS.filter(p => tableFilter === "All" || p.id === tableFilter).map((pillar, pIdx) => {
                      const pillarIndicators = filteredIndicators.filter(ind => ind.pillar === pillar.id);
                      if (pillarIndicators.length === 0) return null;
                      return (
                        <React.Fragment key={pillar.id}>
                          {tableFilter === "All" && (
                            <tr className="bg-slate-50/50">
                              <td colSpan={4} className="py-2 px-3">
                                <span className="font-extrabold text-[10px] uppercase tracking-wider" style={{ color: pillar.color }}>
                                  {t.university.pillarLabel || "Ustun"} {pillar.id}: {pillar[('name_' + lang.toLowerCase()) as keyof typeof pillar] as string}
                                </span>
                              </td>
                            </tr>
                          )}
                          {pillarIndicators.map((ind) => {
                            const score = uni.indicators[String(ind.id)];
                            return (
                              <tr key={ind.id} className="hover:bg-slate-50">
                                <td className="py-2.5 px-3 font-bold text-slate-500">{ind.id}</td>
                                <td className="py-2.5 px-3 font-semibold text-[#0F172A]">{ind[('name_' + lang.toLowerCase()) as keyof typeof ind] as string}</td>
                                <td className="py-2.5 px-3 text-center font-semibold text-slate-500">{ind.max}</td>
                                <td className="py-2.5 px-3 text-right font-bold text-[#2563EB]">
                                  {score !== undefined ? score.toFixed(2) : "-"}
                                </td>
                              </tr>
                            );
                          })}
                        </React.Fragment>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="mt-8">
              <h3 className="text-lg font-extrabold text-[#0F172A] mb-4">{t.university.similarUnis || "Mintaqaviy O'xshash Universitetlar"}</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
                {(() => {
                  const byDiff = (list: University[]) => list
                    .filter(ux => ux.id !== uni.id)
                    .map(ux => ({ ...ux, diff: Math.abs(ux.total - uni.total) }))
                    .sort((a, b) => a.diff - b.diff);
                  const sameCountry = byDiff(UNIVERSITIES.filter(ux => ux.countryCode === uni.countryCode)).slice(0, 3);
                  const regional = byDiff(UNIVERSITIES).filter(ux => !sameCountry.some(sc => sc.id === ux.id));
                  return [...sameCountry, ...regional].slice(0, 3);
                })()
                  .map(ux => (
                    <div 
                      key={ux.id} 
                      onClick={() => go("university", ux.slug)}
                      className="bg-white rounded-2xl p-4 border border-slate-100 shadow-sm cursor-pointer hover:border-[#2563EB]/40 hover:shadow-md transition-all flex items-center gap-4 group"
                    >
                      <div className="w-12 h-12 rounded-xl bg-slate-50 border border-slate-100 p-1 flex items-center justify-center shrink-0">
                        {true ? (
                          <UniLogo uni={ux} imgClassName="w-full h-full object-contain mix-blend-multiply" fallbackClassName="text-xs font-black text-slate-400" />
                        ) : (
                          <div className="text-xs font-black text-slate-400">{ux.short.slice(0,3)}</div>
                        )}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-bold text-[#0F172A] truncate group-hover:text-[#2563EB] transition-colors">{ux.name}</div>
                        <div className="text-[10px] font-semibold text-slate-500 mt-0.5">{ux.countryCode} · {ux.total.toFixed(1)} {t.university.scoreUnit || "ball"}</div>
                      </div>
                      <ChevronRight size={16} className="text-slate-300 group-hover:text-[#2563EB] transition-colors" />
                    </div>
                  ))}
              </div>
            </div>
          </Tabs.Content>

          <Tabs.Content value="research" className="outline-none">
            <div className="mb-6 p-4 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Info size={20} className="text-blue-600" />
                <p className="text-sm font-medium text-blue-800">
                  <span dangerouslySetInnerHTML={{ __html: t.university.researchInfo }} />
                </p>
              </div>
              <button onClick={() => go("methodology")} className="shrink-0 px-4 py-2 bg-blue-600 text-white rounded-lg text-xs font-bold hover:bg-blue-700 transition-colors">{t.university.methodologyBtn || "Metodologiya & Nizom"}</button>
            </div>

            <div className="bg-white rounded-3xl p-8 sm:p-12 border border-[rgba(15,23,42,0.08)] shadow-xs">
              <div className="flex flex-col items-center justify-center text-center mb-10">
                <div className="w-16 h-16 bg-[#EFF6FF] text-[#2563EB] rounded-2xl flex items-center justify-center mb-6">
                  <Microscope size={32} />
                </div>
                <h2 className="text-2xl font-black text-[#0F172A] mb-3">{t.university.researchProfile || "Ilmiy Tadqiqotlar Profili"}</h2>
                <p className="text-slate-500 font-medium max-w-lg leading-relaxed">
                  {t.university.researchProfileDesc || "Ushbu bo'limda..."}
                </p>
              </div>
              
              {uni.metrics && (
                <>
                  {/* KPIs */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-12">
                    <div className="bg-slate-50 rounded-2xl border border-slate-200 p-6 flex flex-col justify-center items-center text-center">
                      <div className="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2">{t.university.totalPubs || "Jami Nashrlar (PALL)"}</div>
                      <div className="text-4xl font-black text-[#0F172A]">{(uni.metrics?.PALL || 0).toFixed(0)}</div>
                    </div>
                    <div className="bg-slate-50 rounded-2xl border border-slate-200 p-6 flex flex-col justify-center items-center text-center">
                      <div className="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2">{t.university.totalCits || "Jami Iqtiboslar (C)"}</div>
                      <div className="text-4xl font-black text-[#D97706]">{(uni.metrics?.C || 0).toFixed(0)}</div>
                    </div>
                    <div className="bg-slate-50 rounded-2xl border border-slate-200 p-6 flex flex-col justify-center items-center text-center">
                      <div className="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2">{t.university.openAccess || "Ochiq Kirish (Open Access)"}</div>
                      <div className="text-4xl font-black text-[#0D9488]">{(uni.metrics?.PALL ? (uni.metrics.P_OA / uni.metrics.PALL * 100) : 0).toFixed(1)}%</div>
                    </div>
                    <div className="bg-slate-50 rounded-2xl border border-slate-200 p-6 flex flex-col justify-center items-center text-center">
                      <div className="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2">{lang === "EN" ? "Citations per paper" : lang === "RU" ? "Цитирований на статью" : "Bir maqolaga iqtibos"}</div>
                      <div className="text-4xl font-black text-[#7C3AED]">{uni.metrics?.PALL ? (uni.metrics.C / uni.metrics.PALL).toFixed(2) : "—"}</div>
                      {(() => {
                        const cg = COUNTRY_AGG.find(c => c.key === uni.countryCode);
                        return (
                          <div className="text-[11px] text-slate-500 mt-2">
                            {uni.countryCode}: <b>{cg?.cpp != null ? cg.cpp.toFixed(2) : "—"}</b> · {lang === "EN" ? "Region" : lang === "RU" ? "Регион" : "Mintaqa"}: <b>{REGION_AGG.cpp != null ? REGION_AGG.cpp.toFixed(2) : "—"}</b>
                          </div>
                        );
                      })()}
                    </div>
                  </div>

                  
                    {/* Indicator Score KPIs - Real indicators from data */}
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-8">
                      <div className="p-5 rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
                        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">{t.university.publicationsScore || "Nashrlar balli"} (I-1)</p>
                        <p className="text-2xl font-black text-[#2563EB]">{uni.indicators["1"] !== undefined ? uni.indicators["1"].toFixed(2) : "-"}</p>
                        <p className="text-[10px] text-slate-400 mt-1">{t.university.maxShort || "maks"}: 10.0</p>
                      </div>
                      <div className="p-5 rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
                        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">{t.university.citationsScore || "Iqtiboslar balli"} (I-2)</p>
                        <p className="text-2xl font-black text-[#10B981]">{uni.indicators["2"] !== undefined ? uni.indicators["2"].toFixed(2) : "-"}</p>
                        <p className="text-[10px] text-slate-400 mt-1">{t.university.maxShort || "maks"}: 10.0</p>
                      </div>
                      <div className="p-5 rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
                        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">{t.university.openAccessScore || "Open Access balli"} (II-5)</p>
                        <p className="text-2xl font-black text-[#7C3AED]">{uni.indicators["5"] !== undefined ? uni.indicators["5"].toFixed(2) : "-"}</p>
                        <p className="text-[10px] text-slate-400 mt-1">{t.university.maxShort || "maks"}: 10.0</p>
                      </div>
                      <div className="p-5 rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
                        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">{t.university.collaborationScore || "Hamkorlik balli"} (IV-9)</p>
                        <p className="text-2xl font-black text-[#F59E0B]">{uni.indicators["9"] !== undefined ? uni.indicators["9"].toFixed(2) : "-"}</p>
                        <p className="text-[10px] text-slate-400 mt-1">{t.university.maxShort || "maks"}: 7.0</p>
                      </div>
                    </div>

                    {/* YoY Chart */}
                  <div className="bg-white rounded-2xl border border-slate-200 p-6 md:p-8">
                    <h3 className="text-lg font-bold text-[#0F172A] mb-2">{(t.university as any).pubDynamics || "Nashrlar dinamikasi (2021-2025)"}</h3>
                    <p className="text-sm text-slate-500 mb-8">
                      {(t.university as any).pubDynamicsDesc || "Universitetning so'nggi 5 yildagi nashrlar va iqtiboslar o'sish dinamikasi."}
                      <br/>
                      <span className="text-xs text-slate-400 mt-1 inline-block">
                        {lang === "UZ" ? "* Eslatma: So'nggi yillardagi nashrlar hali ko'p iqtibos yig'ishga ulgurmaganligi sababli joriy yillarda pasayish kuzatilishi tabiiy." : 
                         lang === "RU" ? "* Примечание: Снижение цитируемости в последние годы естественно, так как новые публикации еще не успели накопить цитирования." : 
                         "* Note: A drop in citations in recent years is expected, as newer publications haven't yet accumulated citations."}
                      </span>
                    </p>
                    
                    <div className="w-full h-80">
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart
                            data={researchByYear(uni.id).rows}
                            margin={{ top: 20, right: 30, left: 0, bottom: 5 }}
                          >
                            <defs>
                              <linearGradient id="colorCitations" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#2563EB" stopOpacity={0.1}/>
                                <stop offset="95%" stopColor="#2563EB" stopOpacity={0}/>
                              </linearGradient>
                              <linearGradient id="colorPublications" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#10B981" stopOpacity={0.1}/>
                                <stop offset="95%" stopColor="#10B981" stopOpacity={0}/>
                              </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                            <XAxis 
                              dataKey="year" 
                              axisLine={false}
                              tickLine={false}
                              tick={{ fill: '#64748B', fontSize: 12, fontWeight: 600 }}
                              dy={10}
                            />
                            <YAxis 
                              yAxisId="left"
                              axisLine={false}
                              tickLine={false}
                              tick={{ fill: '#64748B', fontSize: 12 }}
                            />
                            <YAxis 
                              yAxisId="right"
                              orientation="right"
                              axisLine={false}
                              tickLine={false}
                              tick={{ fill: '#64748B', fontSize: 12 }}
                            />
                            <Tooltip
                              contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }}
                              itemStyle={{ fontWeight: 600 }}
                            />
                            <Legend wrapperStyle={{ paddingTop: '20px' }} />
                            <Area yAxisId="left" type="monotone" name={(t.university as any).totalCits || "Iqtiboslar"} dataKey="citations" stroke="#2563EB" strokeWidth={2} fillOpacity={1} fill="url(#colorCitations)" activeDot={{ r: 6 }} dot={false} />
                            <Area yAxisId="right" type="monotone" name={(t.university as any).totalPubs || "Nashrlar"} dataKey="publications" stroke="#10B981" strokeWidth={2} fillOpacity={1} fill="url(#colorPublications)" activeDot={{ r: 6 }} dot={false} />
                          </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </>
              )}
            </div>
          </Tabs.Content>

          <Tabs.Content value="evidence" className="outline-none">
            <div className="bg-white rounded-3xl p-6 sm:p-10 border border-[rgba(15,23,42,0.08)] shadow-xs">
              <div className="flex items-center gap-3 mb-8">
                <div className="w-12 h-12 bg-emerald-50 text-emerald-500 rounded-xl flex items-center justify-center">
                  <CheckCircle2 size={24} />
                </div>
                <div>
                  <h2 className="text-2xl font-black text-[#0F172A]">{t.university.timelineTitle || "Ma'lumotlarni Tasdiqlash Jarayoni"}</h2>
                  <p className="text-sm text-slate-500 font-medium mt-1">{t.university.vpDescProcess ? t.university.vpDescProcess.replace("{count}", String(INDICATORS.length)) : "Ushbu jarayon barcha 13 ta indikator uchun yagona standart doirasida amalga oshiriladi."}</p>
                </div>
              </div>

              <div className="relative border-l-2 border-slate-100 ml-6 mt-8 space-y-8 pb-4">
                {timelineSteps.filter(s => s.status === 'current').map((step, idx) => (
                  <div key={idx} className="relative pl-8">
                    <div className={`absolute -left-[11px] top-1 w-[20px] h-[20px] rounded-full flex items-center justify-center border-4 border-white transition-colors
                      ${step.status === 'completed' ? 'bg-emerald-500' : step.status === 'current' ? 'bg-[#2563EB]' : 'bg-slate-200'}
                    `}>
                      {step.status === 'completed' && <Check size={10} className="text-white" strokeWidth={4} />}
                      {step.status === 'current' && <div className="w-2 h-2 rounded-full bg-white" />}
                    </div>
                    
                    <div className={`${step.status === 'upcoming' ? 'opacity-50' : 'opacity-100'} transition-opacity`}>
                      <div className="flex items-center gap-3 mb-1">
                        <h4 className={`text-base font-bold ${step.status === 'current' ? 'text-[#2563EB]' : 'text-[#0F172A]'}`}>
                          {step.title}
                        </h4>
                        <span className="text-[11px] font-mono font-bold text-slate-400 bg-slate-50 px-2 py-0.5 rounded-md border border-slate-100">
                          {step.date}
                        </span>
                      </div>
                      <p className="text-sm font-medium text-slate-500 max-w-2xl leading-relaxed">
                        {step.status === 'completed' && t.university.vpDescCompleted}
                        {step.status === 'current' && t.university.vpDescCurrent}
                        {step.status === 'upcoming' && t.university.vpDescUpcoming}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </Tabs.Content>
        </Tabs.Root>
        


      </div>
    </TooltipPrimitive.Provider>
  );
}

// UNIVERSITIES PAGE
// ─────────────────────────────────────────────────────────────────────────────
function UniversitiesPage() {
  const { go, t, lang } = useApp();
  const [filterCountry, setFilterCountry] = useState<string>("All");
  const [searchQuery, setSearchQuery] = useState("");

  // Tartib reyting sahifasidagi bilan bir xil: OTMlar soni bo'yicha kamayish tartibida
  const countries = useMemo(() => {
    const order = COUNTRY_STATS.map(c => c.country);
    const list = Array.from(new Set(UNIVERSITIES.map(u => u.country)))
      .sort((a, b) => {
        const ia = order.indexOf(a), ib = order.indexOf(b);
        return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
      });
    return ["All", ...list];
  }, []);

  const filtered = useMemo(() => {
    let res = UNIVERSITIES;
    if (filterCountry !== "All") {
      res = res.filter(u => u.country === filterCountry);
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      res = res.filter(u => 
        u.name.toLowerCase().includes(q) || 
        u.short.toLowerCase().includes(q) || 
        (u.domain && u.domain.toLowerCase().includes(q))
      );
    }
    return [...res].sort((a, b) => a.name.localeCompare(b.name));
  }, [filterCountry, searchQuery]);

  // Group by first letter
  const grouped = useMemo(() => {
    const groups: Record<string, typeof UNIVERSITIES> = {};
    for (const u of filtered) {
      const letter = u.name.charAt(0).toUpperCase();
      if (!groups[letter]) groups[letter] = [];
      groups[letter].push(u);
    }
    return groups;
  }, [filtered]);

  const letters = Object.keys(grouped).sort();

  const handleScrollToLetter = (letter: string) => {
    const el = document.getElementById(`letter-${letter}`);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-24 flex flex-col md:flex-row gap-8 relative items-start">
      
      {/* Sticky A-Z Nav */}
      <div className="hidden md:flex flex-col sticky top-24 shrink-0 bg-white p-2 rounded-2xl border border-[rgba(15,23,42,0.06)] shadow-sm">
        {letters.length === 0 ? (
          <span className="text-xs text-slate-300 p-2">-</span>
        ) : (
          letters.map(letter => (
            <button 
              key={letter}
              onClick={() => handleScrollToLetter(letter)}
              className="w-8 h-8 flex items-center justify-center text-xs font-bold text-slate-500 hover:text-[#2563EB] hover:bg-blue-50 rounded-lg transition-colors"
            >
              {letter}
            </button>
          ))
        )}
      </div>

      <div className="flex-1 min-w-0">
        <div className="mb-8">
          <h1 className="text-3xl font-extrabold text-[#0F172A] mb-2">{t.nav.universities}</h1>
          <p className="text-sm text-[#64748B] mb-6">{lang === "EN" ? `All ${UNIVERSITIES.length} ranked institutions in alphabetical order — open any card for the full profile.` : lang === "RU" ? `Все ${UNIVERSITIES.length} вузов рейтинга в алфавитном порядке — откройте карточку, чтобы увидеть профиль.` : `Reytingdagi barcha ${UNIVERSITIES.length} ta OTM alifbo tartibida — to'liq profilni ko'rish uchun kartani oching.`}</p>
          
          <div className="flex flex-col gap-4">
            {/* Search */}
            <div className="relative max-w-md">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
              <input
                type="text"
                placeholder={lang === "UZ" ? "Qidirish (nomi, qisqartmasi)..." : lang === "RU" ? "Поиск (название, аббревиатура)..." : "Search (name, abbreviation)..."}
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="w-full bg-white border border-[rgba(15,23,42,0.1)] rounded-xl pl-11 pr-4 py-3 text-sm font-semibold text-[#0F172A] focus:outline-none focus:border-[#2563EB] focus:ring-4 focus:ring-[#2563EB]/10 transition-all shadow-sm"
              />
            </div>

            {/* Pill Filters */}
            <div className="flex items-center gap-2 overflow-x-auto pb-2 scrollbar-hide" style={{ msOverflowStyle: 'none', scrollbarWidth: 'none' }}>
              {countries.map(c => (
                <button
                  key={c}
                  onClick={() => setFilterCountry(c)}
                  className={`px-4 py-2 rounded-xl text-sm font-bold whitespace-nowrap transition-all border ${
                    filterCountry === c 
                      ? "bg-[#2563EB] text-white border-[#2563EB] shadow-md" 
                      : "bg-white text-[#64748B] border-[rgba(15,23,42,0.08)] hover:bg-slate-50 hover:text-[#0F172A]"
                  }`}
                >
                  {c === "All" ? (t.rankings.filterAllCountries || "Barcha davlatlar") : `${FLAG_MAP[c] || ""} ${c}`}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Mobile A-Z jump */}
        <div className="flex md:hidden items-center gap-1 overflow-x-auto pb-4 mb-4 scrollbar-hide sticky top-[72px] z-20 bg-[#F8FAFC]" style={{ msOverflowStyle: 'none', scrollbarWidth: 'none' }}>
          {letters.map(letter => (
            <button 
              key={letter}
              onClick={() => handleScrollToLetter(letter)}
              className="px-3 py-1.5 shrink-0 text-sm font-bold bg-white text-slate-500 border border-[rgba(15,23,42,0.06)] shadow-sm rounded-lg hover:text-[#2563EB]"
            >
              {letter}
            </button>
          ))}
        </div>

        {filtered.length === 0 ? (
          <div className="text-center py-20 text-[#64748B] bg-white rounded-2xl border border-slate-200">
            {t.rankings.noResults || "Ma'lumot topilmadi"}
          </div>
        ) : (
          <div className="flex flex-col gap-10">
            {letters.map(letter => (
              <div key={letter} id={`letter-${letter}`} className="scroll-mt-32">
                <h2 className="text-2xl font-black text-[#0F172A] mb-4 pb-2 border-b-2 border-slate-100 flex items-center gap-3">
                  <span className="w-10 h-10 flex items-center justify-center bg-[#2563EB]/10 text-[#2563EB] rounded-xl">{letter}</span>
                </h2>
                
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                  {grouped[letter].map(u => (
                    <div 
                      key={u.id}
                      onClick={() => go("university", u.slug)}
                      className="bg-white rounded-2xl p-4 border border-[rgba(15,23,42,0.06)] shadow-xs hover:shadow-md hover:border-[#2563EB]/30 transition-all cursor-pointer group flex flex-col h-full relative overflow-hidden"
                    >
                      {/* Small Rank Badge */}
                      <div className="absolute top-0 right-0 bg-slate-50 border-b border-l border-[rgba(15,23,42,0.06)] px-2.5 py-1 rounded-bl-xl font-mono font-bold text-[10px] text-slate-400 group-hover:text-[#2563EB] transition-colors">
                        #{u.rank}
                      </div>
                      
                      <div className="flex items-start gap-3 mb-3 pr-8">
                        <div className="w-12 h-12 rounded-xl bg-white border border-slate-100 p-1 flex items-center justify-center shrink-0 shadow-xs">
                          <UniLogo uni={u} letters={5} imgClassName="w-full h-full object-contain mix-blend-multiply" fallbackClassName="font-bold text-slate-400 text-sm" />
                        </div>
                        <div className="flex-1 min-w-0 pt-0.5">
                          <div className="flex items-center gap-1 mb-0.5">
                            <span className="text-[10px] leading-none">{FLAG_MAP[u.countryCode] || "🌐"}</span>
                            <span className="text-[10px] font-bold text-[#64748B] uppercase truncate">{u.country}</span>
                          </div>
                          <h3 className="font-bold text-[13px] text-[#0F172A] leading-tight line-clamp-3 group-hover:text-[#2563EB] transition-colors" title={u.name}>
                            {u.name}
                          </h3>
                        </div>
                      </div>
                      <div className="mt-auto flex items-center justify-between pt-3 border-t border-slate-50">
                        <span className="text-[11px] font-semibold text-[#64748B] bg-slate-50 border border-slate-100 px-2 py-0.5 rounded-md">
                          {u.short || u.countryCode}
                        </span>
                        <span className="text-[10px] font-bold text-[#2563EB] flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity translate-x-[-4px] group-hover:translate-x-0">
                          {t.rankings.viewProfile || "Profil"} <ArrowRight size={10} />
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// 4. ANALYTICS DASHBOARD PAGE
// ─────────────────────────────────────────────────────────────────────────────
// "Mamlakat (n=52)" kabi yorliqni ikki qatorga bo'lib chizadi
const TwoLineTick = (props: any) => {
  const { x, y, payload } = props;
  const m = String(payload?.value ?? "").match(/^(.*?)\s*(\(n=\d+\))$/);
  const main = m ? m[1] : String(payload?.value ?? "");
  return (
    <g transform={`translate(${x},${y})`}>
      <text x={0} y={0} dy={12} textAnchor="middle" fontSize={11} fill="#64748B">{main}</text>
      {m && <text x={0} y={0} dy={26} textAnchor="middle" fontSize={10} fill="#94A3B8">{m[2]}</text>}
    </g>
  );
};

function AnalyticsPage() {
  const { t, lang } = useApp();
  
  const [lbPillar, setLbPillar] = useState<string>("ALL");
  const [lbCountry, setLbCountry] = useState<string>("ALL");
  const [pdfMsg, setPdfMsg] = useState<string>("");
  const L3 = (uz: string, en: string, ru: string) => (lang === "EN" ? en : lang === "RU" ? ru : uz);
  const TREND_COLORS = ["#2563EB", "#14B8A6", "#7C3AED", "#F59E0B", "#EF4444"];
  const nByCountry: Record<string, number> = Object.fromEntries(COUNTRY_STATS.map(c => [c.country, c.count]));
  const withN = (country: string) => `${country} (n=${nByCountry[country] ?? 0})`;

  const downloadAnalyticsPdf = async () => {
    setPdfMsg("");
    const url = `${import.meta.env.BASE_URL}reports/${lang.toLowerCase()}/analytics.pdf`;
    try {
      const r = await fetch(url, { method: "HEAD" });
      if (!r.ok || !(r.headers.get("content-type") || "").includes("pdf")) throw new Error("missing");
      const a = document.createElement("a");
      a.href = url; a.download = `CA-IT_Rank_Analytics_${lang}.pdf`; a.target = "_blank";
      document.body.appendChild(a); a.click(); document.body.removeChild(a);
    } catch {
      setPdfMsg(L3("PDF hisobot hali shakllantirilmagan.", "The PDF report has not been generated yet.", "PDF-отчёт ещё не сформирован."));
    }
  };

  const regionalResearchData = useMemo(() => {
    return COUNTRY_STATS.map(c => {
      const unis = UNIVERSITIES.filter(u => u.country === c.country);
      const totalPubs = unis.reduce((sum, u) => sum + (u.metrics?.PALL || 0), 0);
      const totalCits = unis.reduce((sum, u) => sum + (u.metrics?.C || 0), 0);
      return {
        country: withN(c.country), publications: totalPubs, citations: totalCits,
        pubsPerUni: Math.round(totalPubs / (unis.length || 1)), citsPerUni: Math.round(totalCits / (unis.length || 1)),
        fill: TREND_COLORS[[...COUNTRY_STATS].map(x => x.country).sort().indexOf(c.country) % 5],
      };
    });
  }, [t, lang]);

  const countryBarData = useMemo(() => {
    return COUNTRY_STATS.map((c) => ({
      country: withN(c.country),
      avg: c.avg,
      med: c.med,
      max: c.max,
    }));
  }, [t, lang]);

  const perUniData = useMemo(() => [
    ...regionalResearchData,
    { country: L3("Mintaqa", "Region", "Регион") + ` (n=${REGION_AGG.n})`, pubsPerUni: Math.round(REGION_AGG.pubsPerUni), citsPerUni: Math.round(REGION_AGG.citsPerUni), fill: "#64748B" },
  ], [regionalResearchData, lang]);

  const cppData = useMemo(() => [
    ...COUNTRY_STATS.map(c => {
      const g = COUNTRY_AGG.find(x => x.key === c.countryCode);
      return { country: withN(c.country), cpp: g && g.cpp !== null ? Number(g.cpp.toFixed(2)) : 0, fill: TREND_COLORS[[...COUNTRY_STATS].map(x => x.country).sort().indexOf(c.country) % 5] };
    }),
    { country: L3("Mintaqa", "Region", "Регион") + ` (n=${REGION_AGG.n})`, cpp: REGION_AGG.cpp !== null ? Number(REGION_AGG.cpp.toFixed(2)) : 0, fill: "#64748B" },
  ], [lang]);

  const hoveredUniRef = useRef<{name: string, full?: string, score: number} | null>(null);
  const distData = useMemo(() => {
    const ranges = [
      { label: "<40", min: 0, max: 39.99 },
      { label: "40-49", min: 40, max: 49.99 },
      { label: "50-59", min: 50, max: 59.99 },
      { label: "60-69", min: 60, max: 69.99 },
      { label: "70-79", min: 70, max: 79.99 },
      { label: "80-100", min: 80, max: 100 },
    ];
    
    return ranges.map(r => {
      const unis = UNIVERSITIES.filter(u => u.total >= r.min && u.total <= r.max).sort((a,b) => a.total - b.total);
      const row: any = { name: r.label, count: unis.length };
      unis.forEach((u, i) => {
        row[`u${i}_val`] = 1;
        row[`u${i}_name`] = u.short;
        row[`u${i}_full`] = u.name;
        row[`u${i}_score`] = Number(u.total.toFixed(1));
      });
      return row;
    });
  }, [t, lang]);

  const maxBars = useMemo(() => {
    let max = 0;
    distData.forEach(d => {
        if (d.count > max) max = d.count;
    });
    return max;
  }, [distData]);
  
  const CustomHistTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      if (hoveredUniRef.current) {
        return (
          <div className="bg-white p-3 rounded-xl shadow-lg border border-slate-100 z-50">
            <p className="font-semibold text-slate-800">{hoveredUniRef.current.name}</p>
            {hoveredUniRef.current.full && <p className="text-xs text-slate-500 max-w-[220px] leading-snug">{hoveredUniRef.current.full}</p>}
            <p className="text-sm text-slate-600">
              {(t.analytics as any).scoreBarTooltip || "Umumiy Ball"}: <span className="font-bold text-blue-600">{hoveredUniRef.current.score}</span>
            </p>
          </div>
        );
      }

      const totalEntry = payload.find((p: any) => p.dataKey === 'count');
      const count = totalEntry ? totalEntry.value : payload[0].payload.count;
      return (
        <div className="bg-white p-3 rounded-xl shadow-lg border border-slate-100 z-50">
           <p className="font-semibold text-slate-800">{(t.analytics as any).universitiesCount || "Universitetlar soni"}</p>
           <p className="text-sm text-slate-600">{(t.analytics as any).total || "Jami"}: <span className="font-bold text-blue-600">{count}</span> ta</p>
        </div>
      );
    }
    return null;
  };
  
  

  const analyticsKpis = useMemo(() => {
    const scores = UNIVERSITIES.map(u => u.total).sort((a, b) => a - b);
    const avgScore = (scores.reduce((sum, val) => sum + val, 0) / scores.length).toFixed(1);
    
    const mid = Math.floor(scores.length / 2);
    const medianScore = scores.length % 2 !== 0 ? scores[mid].toFixed(1) : ((scores[mid - 1] + scores[mid]) / 2).toFixed(1);
    
    const maxU = UNIVERSITIES.reduce((max, u) => u.total > max.total ? u : max, UNIVERSITIES[0]);
    const maxScore = maxU.total.toFixed(1);
    const maxSub = `${maxU.short} (${maxU.countryCode})`;
    
    const totalPALL = UNIVERSITIES.reduce((sum, u) => sum + (u?.metrics?.PALL || 0), 0);
    const totalCitations = UNIVERSITIES.reduce((sum, u) => sum + (u?.metrics?.C || 0), 0);
    
    const participationRate = `${META.totalRanked} / ${META.totalScanned}`;
    const activeCountries = `${COUNTRY_STATS.length}`;
    
    const totalOA = UNIVERSITIES.reduce((sum, u) => sum + (u.metrics?.P_OA || 0), 0);
    const avgOA = ((totalOA / totalPALL) * 100).toFixed(1) + '%';
    
    const cpp = REGION_AGG.cpp !== null ? REGION_AGG.cpp.toFixed(2) : "—";
    return { avgScore, medianScore, maxScore, maxSub, totalPALL, totalCitations, participationRate, activeCountries, avgOA, cpp };
  }, []);

  
  const pillarCompData = useMemo(() => {
    const data = [
      { pillar: ((t.analytics as any).pillarNamesChart || [])[0] || "IT Tadqiqot", index: 0 },
      { pillar: ((t.analytics as any).pillarNamesChart || [])[1] || "Ochiq Fan", index: 1 },
      { pillar: ((t.analytics as any).pillarNamesChart || [])[2] || "Innovatsiya", index: 2 },
      { pillar: ((t.analytics as any).pillarNamesChart || [])[3] || "Integratsiya", index: 3 },
      { pillar: ((t.analytics as any).pillarNamesChart || [])[4] || "Raqamli Ekosistema", index: 4 }
    ];
    
    const byCountry = {};
    UNIVERSITIES.forEach(u => {
      if (!byCountry[u.countryCode]) byCountry[u.countryCode] = { count: 0, p: [0,0,0,0,0] };
      byCountry[u.countryCode].count += 1;
      u.p.forEach((val, i) => byCountry[u.countryCode].p[i] += val);
    });
    
    return data.map(d => {
      const row = { pillar: d.pillar };
      Object.keys(byCountry).forEach(cc => {
        row[cc] = Number((byCountry[cc].p[d.index] / byCountry[cc].count).toFixed(1));
      });
      return row;
    });
  }, [t, lang]);

  const top10List = useMemo(() => {
    let list = [...UNIVERSITIES];
    if (lbCountry !== "ALL") {
      list = list.filter(u => u.countryCode === lbCountry);
    }
    
    if (lbPillar === "ALL") {
      list.sort((a, b) => b.total - a.total);
    } else {
      const pIdx = parseInt(lbPillar);
      list.sort((a, b) => b.p[pIdx] - a.p[pIdx]);
    }
    return list.slice(0, 10);
  }, [lbPillar, lbCountry]);

  // Generate heatmap data dynamically
  const heatMapCountries = Object.keys(pillarCompData[0] || {}).filter(k => k !== "pillar").sort();

  // Regional Research Output
  const { pubTrendData, citTrendData, trendCountries, nPubs, nCits } = useMemo(() => {
    // Collect data per year and country
    const yearPubs: Record<string, Record<string, number>> = {};
    const yearCits: Record<string, Record<string, number>> = {};
    const countriesSet = new Set<string>();

    // Faqat yillik taqsimoti tekshiruvdan o'tgan (yig'indisi PALL / C ga teng) OTMlar qo'shiladi
    let nPubs = 0, nCits = 0;
    UNIVERSITIES.forEach(u => {
      const r = researchByYear(u.id);
      if (!r.rows.length) return;
      countriesSet.add(u.country);
      if (r.pubsVerified) nPubs++;
      if (r.citsVerified) nCits++;
      r.rows.forEach(d => {
        const y = String(d.year);
        if (!yearPubs[y]) yearPubs[y] = { year: y } as any;
        if (!yearCits[y]) yearCits[y] = { year: y } as any;
        if (d.publications !== null) yearPubs[y][u.country] = (yearPubs[y][u.country] || 0) + d.publications;
        if (d.citations !== null) yearCits[y][u.country] = (yearCits[y][u.country] || 0) + d.citations;
      });
    });

    const pubTrendData = Object.values(yearPubs).sort((a: any, b: any) => Number(a.year) - Number(b.year));
    const citTrendData = Object.values(yearCits).sort((a: any, b: any) => Number(a.year) - Number(b.year));
    const trendCountries = Array.from(countriesSet).sort();

    return { pubTrendData, citTrendData, trendCountries, nPubs, nCits };
  }, []);


  const getHeatColor = (val: number, pIdx: number = 0) => {
    // Amplify the difference for smaller values and keep lightness high enough for dark text
    const intensity = Math.pow(Math.min(1, Math.max(0, val / 100)), 0.6);
    const hues = [220, 160, 280, 20, 320];
    const hue = hues[pIdx % hues.length];
    const lightness = 95 - (intensity * 40); // 95% down to 55%
    return `hsl(${hue}, 85%, ${lightness}%)`;
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12">
      <PageHeader
        tag={(t.analytics as any).deepInsights || "Deep Insights"}
        title={t.analytics.title}
        sub={t.analytics.subtitle}
      >
        <div className="flex flex-col items-start md:items-end gap-1">
          <button onClick={downloadAnalyticsPdf} className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#0F172A] text-white text-sm font-bold hover:bg-[#1E293B] transition-colors">
            <Download size={16} /> {L3("Tahlil hisoboti (PDF)", "Analytics report (PDF)", "Аналитический отчёт (PDF)")}
          </button>
          {pdfMsg && <span className="text-xs text-[#B45309]">{pdfMsg}</span>}
        </div>
      </PageHeader>

      {/* KPI Cards Row */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 mb-8">
        {[
          { label: t.analytics.avgScore || "O'rtacha Ball", value: analyticsKpis.avgScore, sub: (t.analytics as any).subRegion, color: "#2563EB", icon: Activity },
          { label: t.analytics.maxScore || "Eng yuqori", value: analyticsKpis.maxScore, sub: analyticsKpis.maxSub, color: "#7C3AED", icon: Award },
          { label: t.analytics.totalPublications || "Ko'rib chiqilgan nashrlar", value: analyticsKpis.totalPALL.toLocaleString(), sub: (t.analytics as any).subITPubs, color: "#F59E0B", icon: FileText },
          { label: t.analytics.totalCits, value: analyticsKpis.totalCitations.toLocaleString(), sub: (t.analytics as any).subITCits, color: "#3B82F6", icon: FileText },
          { label: (t.analytics as any).participationRate, value: analyticsKpis.participationRate, sub: L3(`Skan qilinganlardan · ${STATUS.developing} rivojlanayotgan · ${STATUS.excluded} chiqarilgan`, `Of screened · ${STATUS.developing} developing · ${STATUS.excluded} excluded`, `Из рассмотренных · ${STATUS.developing} развивающихся · ${STATUS.excluded} исключено`), color: "#EF4444", icon: Activity },
          { label: (t.analytics as any).countryCoverage, value: analyticsKpis.activeCountries, sub: (t.analytics as any).subParticipating, color: "#8B5CF6", icon: Globe },
          { label: (t.analytics as any).avgOA, value: analyticsKpis.avgOA, sub: (t.analytics as any).subOAScore, color: "#10B981", icon: CheckCircle2 },
          { label: L3("Bir maqolaga iqtibos", "Citations per paper", "Цитирований на статью"), value: analyticsKpis.cpp, sub: L3("Mintaqa: jami C / jami PALL", "Region: total C / total PALL", "Регион: сумма C / сумма PALL"), color: "#14B8A6", icon: BookOpen },
        ].map((k, i) => (
          <div key={i} className="p-5 rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold text-[#64748B]">{k.label}</span>
              <k.icon size={18} style={{ color: k.color }} />
            </div>
            <div>
              <p className="text-3xl font-black text-[#0F172A] tracking-tight">{k.value}</p>
              <p className="text-xs text-[#64748B] mt-1 font-medium">{k.sub}</p>
            </div>
          </div>
        ))}
      </div>

      {/* NEW: Leaderboard & Heatmap Grid */}
      <div className="grid lg:grid-cols-3 gap-6 mb-8">
        
        {/* Leaderboard (Takes 1/3) */}
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col col-span-1 h-[450px]">
          <div className="mb-4">
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">Top-10 Leaderboard</h3>
            <p className="text-xs text-[#64748B]">{(t.analytics as any).combinedLeaders}</p>
          </div>
          
          <div className="flex gap-2 mb-4">
            <select 
              value={lbPillar} 
              onChange={(e) => setLbPillar(e.target.value)}
              className="text-xs bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5 outline-none font-medium flex-1"
            >
              <option value="ALL">{(t.analytics as any).overallScore}</option>
              {PILLARS.map((p, i) => <option key={i} value={i.toString()}>{lang === 'UZ' ? p.name_uz : lang === 'RU' ? p.name_ru : p.name_en}</option>)}
            </select>
            <select 
              value={lbCountry} 
              onChange={(e) => setLbCountry(e.target.value)}
              className="text-xs bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5 outline-none font-medium flex-1"
            >
              <option value="ALL">{(t.analytics as any).allCountries}</option>
              {heatMapCountries.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>

          <div className="flex-1 overflow-y-auto pr-2 space-y-2">
            {top10List.map((u, i) => (
              <div key={u.id} className="flex items-center gap-3 p-2 hover:bg-slate-50 rounded-xl transition-colors">
                <div className="w-6 h-6 flex items-center justify-center bg-slate-100 rounded-md text-xs font-bold text-slate-500 shrink-0">
                  {i + 1}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-bold text-[#0F172A] truncate" title={u.name}>{u.short}</p>
                  <p className="text-[11px] text-slate-500 truncate leading-tight" title={u.name}>{u.name}</p>
                </div>
                <div className="text-right shrink-0 flex items-center gap-2">
                  <span className="text-sm font-black text-[#2563EB]">
                    {lbPillar === "ALL" ? u.total.toFixed(1) : u.p[parseInt(lbPillar)].toFixed(1)}
                  </span>
                  <CountryBadge country={u.countryCode} size="sm" />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Heatmap (Takes 2/3) */}
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col lg:col-span-2 h-[450px]">
          <div className="mb-4">
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{(t.analytics as any).heatmapTitle}</h3>
            <p className="text-xs text-[#64748B]">{(t.analytics as any).heatmapSub}. {L3("Qiymatlar — ustun maksimaliga nisbatan o'rtacha %; n — OTMlar soni.", "Values are the mean % of the pillar maximum; n — number of HEIs.", "Значения — средний % от максимума столпа; n — число вузов.")}</p>
          </div>
          
          <div className="flex-1 overflow-auto rounded-xl border border-slate-100">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs font-bold text-slate-500 sticky top-0">
                <tr>
                  <th className="px-4 py-3 border-b border-slate-100">{(t.analytics as any).heatmapPillar}</th>
                  {heatMapCountries.map(c => (
                    <th key={c} className="px-4 py-3 border-b border-slate-100 text-center">
                      <div className="flex justify-center"><CountryBadge country={c} size="md" /></div>
                      <div className={`mt-1 text-[11px] font-semibold ${(COUNTRY_STATS.find(x => x.countryCode === c)?.count ?? 0) < 3 ? "text-amber-600" : "text-slate-400"}`}>n={COUNTRY_STATS.find(x => x.countryCode === c)?.count ?? 0}</div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {pillarCompData.map((row, i) => (
                  <tr key={i} className="border-b border-slate-50 last:border-0 hover:bg-slate-50/50">
                    <td className="px-4 py-3 font-semibold text-slate-700">{row.pillar}</td>
                    {heatMapCountries.map(c => (
                      <td key={c} className="p-1">
                        <div 
                          className="h-10 w-full rounded-lg flex items-center justify-center font-bold text-slate-800 transition-colors"
                          style={{ backgroundColor: getHeatColor(row[c] as number, i), color: "#1e293b" }}
                        >
                          {row[c]}
                        </div>
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Row 2: Charts Grid - Equal Height */}
      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        {/* Chart 1: Country Comparisons */}
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{t.analytics.countryComparison}</h3>
            <p className="text-xs text-[#64748B] mb-4">{(t.analytics as any).countryComparisonSub}</p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={countryBarData} barGap={4}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="country" tick={<TwoLineTick />} interval={0} height={40} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip cursor={{ fill: '#F8FAFC' }} contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                <Bar dataKey="avg" name={(t.analytics as any).legendAvg} fill="#2563EB" radius={[4, 4, 0, 0]} />
                <Bar dataKey="med" name={(t.analytics as any).legendMedian} fill="#14B8A6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="max" name={(t.analytics as any).legendMax} fill="#7C3AED" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 2: Citations per paper */}
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{L3("Bir maqolaga o'rtacha iqtibos", "Average citations per paper", "Среднее число цитирований на статью")}</h3>
            <p className="text-xs text-[#64748B] mb-4">{L3("Jami iqtibos (C) / jami IT nashr (PALL), 2021–2025", "Total citations (C) / total IT publications (PALL), 2021–2025", "Сумма цитирований (C) / сумма IT-публикаций (PALL), 2021–2025")}</p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cppData} margin={{ top: 20, right: 10, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="country" tick={<TwoLineTick />} interval={0} height={40} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip cursor={{ fill: '#F8FAFC' }} contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                <Bar dataKey="cpp" name={L3("Bir maqolaga iqtibos", "Citations per paper", "Цитирований на статью")} radius={[4, 4, 0, 0]}>
                  {cppData.map((d, i) => <Cell key={i} fill={d.fill} />)}
                  <LabelList dataKey="cpp" position="top" style={{ fontSize: 12, fontWeight: 700, fill: "#0F172A" }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
      
      {/* NEW: Regional Research Output */}
      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{(t.analytics as any).pubBarTitle}</h3>
            <p className="text-xs text-[#64748B] mb-4">{(t.analytics as any).pubVolumeByCountry}</p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={regionalResearchData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="country" tick={<TwoLineTick />} interval={0} height={40} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip cursor={{ fill: '#F8FAFC' }} contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                <Bar dataKey="publications" name={(t.analytics as any).pubBarTitle || "Jami Nashrlar"} radius={[4, 4, 0, 0]} >
                  {regionalResearchData.map((d, i) => <Cell key={i} fill={d.fill} />)}
                  <LabelList dataKey="publications" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#0F172A" }} formatter={(v: number) => v.toLocaleString()} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{(t.analytics as any).citBarTitle}</h3>
            <p className="text-xs text-[#64748B] mb-4">{(t.analytics as any).citVolumeByCountry}</p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={regionalResearchData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="country" tick={<TwoLineTick />} interval={0} height={40} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip cursor={{ fill: '#F8FAFC' }} contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                <Bar dataKey="citations" name={(t.analytics as any).citBarTitle || "Jami Iqtiboslar"} radius={[4, 4, 0, 0]} >
                  {regionalResearchData.map((d, i) => <Cell key={i} fill={d.fill} />)}
                  <LabelList dataKey="citations" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#0F172A" }} formatter={(v: number) => v.toLocaleString()} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Per-HEI averages */}
      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{L3("Bir OTMga o'rtacha nashr", "Average publications per HEI", "Среднее число публикаций на вуз")}</h3>
            <p className="text-xs text-[#64748B] mb-4">{L3("Jami nashr / OTMlar soni — kichik va katta tizimlarni teng solishtirish uchun", "Total publications / number of HEIs — a fair comparison of small and large systems", "Сумма публикаций / число вузов — честное сравнение малых и больших систем")}</p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={perUniData} margin={{ top: 20, right: 10, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="country" tick={<TwoLineTick />} interval={0} height={40} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip cursor={{ fill: '#F8FAFC' }} contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                <Bar dataKey="pubsPerUni" name={L3("Bir OTMga o'rtacha nashr", "Average publications per HEI", "Среднее число публикаций на вуз")} radius={[4, 4, 0, 0]}>
                  {perUniData.map((d, i) => <Cell key={i} fill={d.fill} />)}
                  <LabelList dataKey="pubsPerUni" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#0F172A" }} formatter={(v: number) => v.toLocaleString()} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{L3("Bir OTMga o'rtacha iqtibos", "Average citations per HEI", "Среднее число цитирований на вуз")}</h3>
            <p className="text-xs text-[#64748B] mb-4">{L3("Jami iqtibos / OTMlar soni", "Total citations / number of HEIs", "Сумма цитирований / число вузов")}</p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={perUniData} margin={{ top: 20, right: 10, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="country" tick={<TwoLineTick />} interval={0} height={40} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip cursor={{ fill: '#F8FAFC' }} contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                <Bar dataKey="citsPerUni" name={L3("Bir OTMga o'rtacha iqtibos", "Average citations per HEI", "Среднее число цитирований на вуз")} radius={[4, 4, 0, 0]}>
                  {perUniData.map((d, i) => <Cell key={i} fill={d.fill} />)}
                  <LabelList dataKey="citsPerUni" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#0F172A" }} formatter={(v: number) => v.toLocaleString()} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* NEW: Regional Research Output */}
      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{(t.analytics as any).pubTrendTitle}</h3>
            <p className="text-xs text-[#64748B] mb-4">{(t.analytics as any).pubTrendSub} <span className="text-slate-400">({nPubs}/{UNIVERSITIES.length} {lang === "EN" ? "HEIs with verified yearly data" : lang === "RU" ? "вузов с проверенными годовыми данными" : "OTM, yillik ma'lumoti tekshirilgan"})</span></p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={pubTrendData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#64748B" }} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                {trendCountries.map((c) => (
                  <Line key={c} type="monotone" dataKey={c} name={withN(c)} stroke={TREND_COLORS[trendCountries.indexOf(c) % 5]} strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{(t.analytics as any).citTrendTitle}</h3>
            <p className="text-xs text-[#64748B] mb-4">{(t.analytics as any).citTrendSub} <span className="text-slate-400">({nCits}/{UNIVERSITIES.length} {lang === "EN" ? "HEIs with verified yearly data" : lang === "RU" ? "вузов с проверенными годовыми данными" : "OTM, yillik ma'lumoti tekshirilgan"})</span></p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={citTrendData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#64748B" }} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                {trendCountries.map((c) => (
                  <Line key={c} type="monotone" dataKey={c} name={withN(c)} stroke={TREND_COLORS[trendCountries.indexOf(c) % 5]} strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-3 flex gap-1.5 text-[11px] text-[#64748B] leading-relaxed">
            <Info size={13} className="shrink-0 mt-0.5 text-slate-400" />
            <span>{L3("Iqtiboslar maqola chiqqan yil bo'yicha hisoblanadi: eski maqolalar ko'proq vaqt iqtibos to'plagan, shuning uchun so'nggi yillarda pasayish tabiiy — bu faollik kamayganini anglatmaydi.", "Citations are counted by publication year: older papers have had longer to be cited, so the decline in recent years is natural and does not mean activity fell.", "Цитирования считаются по году публикации: старые статьи дольше набирали цитирования, поэтому снижение в последние годы естественно и не означает падения активности.")}</span>
          </p>
        </div>
      </div>

      {/* Row 3: Distribution Chart */}
      <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
        <div>
          <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{(t.analytics as any).scoreDistribution}</h3>
          <p className="text-xs text-[#64748B] mb-6">{(t.analytics as any).scoreDistSub}</p>
        </div>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={distData} margin={{ top: 20, right: 30, left: 0, bottom: 40 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
              <XAxis 
                dataKey="name" 
                tickLine={false}
                axisLine={false}
                tick={{ fontSize: 12, fill: "#0F172A", fontWeight: "bold" }} 
              />
              <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
              <Tooltip 
                shared={true} 
                content={<CustomHistTooltip />} 
                cursor={{ fill: '#F8FAFC' }} 
              />
              
              {/* Stacked Bars for Universities */}
              {Array.from({ length: maxBars }).map((_, i) => (
                <Bar 
                  key={i} 
                  dataKey={`u${i}_val`} 
                  stackId="a" 
                  stroke="#ffffff" 
                  strokeWidth={1}
                  barSize={50}
                  isAnimationActive={false}
                >
                  {distData.map((entry: any, index: number) => {
                    const uniName = entry[`u${i}_name`];
                    const uniFull = entry[`u${i}_full`];
                    const uniScore = entry[`u${i}_score`];
                    if (!uniName) return <Cell key={`cell-${index}`} fill="transparent" />;
                    
                    return (
                      <Cell 
                        key={`cell-${index}`} 
                        className="histogram-cell"
                        fill={
                          entry.name === "80-100" ? "#8B5CF6" : 
                          entry.name === "70-79" ? "#A78BFA" : 
                          entry.name === "60-69" ? "#C4B5FD" : 
                          entry.name === "50-59" ? "#DDD6FE" : "#EDE9FE"
                        }
                        onMouseEnter={() => {
                          hoveredUniRef.current = { name: uniName, full: uniFull, score: uniScore };
                        }}
                        onMouseLeave={() => {
                          hoveredUniRef.current = null;
                        }}
                      />
                    );
                  })}
                </Bar>
              ))}
              
              {/* Line graph overlay for distribution curve */}
              <Line 
                type="monotone" 
                dataKey="count" 
                stroke="#3B82F6" 
                strokeWidth={3} 
                dot={{ r: 5, fill: "#3B82F6", stroke: "#fff", strokeWidth: 2 }} 
                activeDot={{ r: 7 }} 
                name={(t.analytics as any).universitiesCount || "Universitetlar soni"}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>

    </div>
  );
}


function MethodologyPage() {
  const { t, lang } = useApp();
  const m = (t.methodology as any) || t.methodology;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12">
      <PageHeader
        tag="Governance & Formulae"
        title={m.title || t.methodology.title}
        sub={m.subtitle || t.methodology.subtitle}
      />

      {/* 5 Pillars Summary */}
      <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-8">
        <h2 className="text-xl font-extrabold text-[#0F172A] mb-6">{m.fivePillarsTitle || t.methodology.fivePillarsTitle}</h2>
        <div className="grid md:grid-cols-5 gap-4">
          {PILLARS.map((p) => (
            <div key={p.id} className="p-5 rounded-2xl bg-[#F8FAFC] border border-slate-100">
              <div className="w-8 h-8 rounded-lg flex items-center justify-center font-black text-sm mb-3" style={{ background: `${p.color}20`, color: p.color }}>
                {p.id}
              </div>
              <h4 className="font-extrabold text-sm text-[#0F172A] mb-1">{lang === "EN" ? p.name_en : lang === "RU" ? p.name_ru : p.name_uz}</h4>
              <p className="text-xs text-[#64748B] mb-3 leading-relaxed">{lang === "EN" ? p.full_en : lang === "RU" ? p.full_ru : p.full_uz}</p>
              <div className="pt-2 border-t border-slate-200 text-[11px] font-bold text-slate-500">
                {lang === "EN" ? "Nominal" : lang === "RU" ? "Номинал" : "Nominal"}: {p.nominal} | {lang === "EN" ? "Effective" : lang === "RU" ? "Эффективный" : "Samarali"}: {p.effective}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Global Rules and Filters */}
      <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-8 border-l-4 border-l-blue-600">
        <h2 className="text-xl font-extrabold text-[#0F172A] mb-4" dangerouslySetInnerHTML={{ __html: m.filtersTitle || "Filtrlash va Ma'lumotlarni Yig'ish Qoidalari" }}></h2>
        <div className="space-y-4 text-sm text-slate-600 leading-relaxed">
          <p><strong dangerouslySetInnerHTML={{ __html: m.filter1Title || "" }}></strong> <span dangerouslySetInnerHTML={{ __html: m.filter1Desc || "" }}></span></p>
          <p><strong dangerouslySetInnerHTML={{ __html: m.filter2Title || "" }}></strong> <span dangerouslySetInnerHTML={{ __html: m.filter2Desc || "" }}></span></p>
          <p><strong dangerouslySetInnerHTML={{ __html: m.filter3Title || "" }}></strong> <span dangerouslySetInnerHTML={{ __html: m.filter3Desc || "" }}></span></p>
        </div>
      </div>
      
      {/* Eligibility Section */}
      <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-8">
        <h2 className="text-xl font-extrabold text-[#0F172A] mb-4" dangerouslySetInnerHTML={{ __html: m.eligibilityTitle || "" }}></h2>
        <p className="text-sm text-slate-600 mb-4" dangerouslySetInnerHTML={{ __html: m.eligibilityDesc || "" }}></p>
        <ul className="text-sm text-slate-600 list-decimal pl-5 space-y-2">
          <li><strong dangerouslySetInnerHTML={{ __html: m.eligibility1Title || "" }}></strong> <span dangerouslySetInnerHTML={{ __html: m.eligibility1Desc || "" }}></span></li>
          <li><strong dangerouslySetInnerHTML={{ __html: m.eligibility2Title || "" }}></strong> <span dangerouslySetInnerHTML={{ __html: m.eligibility2Desc || "" }}></span></li>
          <li><strong dangerouslySetInnerHTML={{ __html: m.eligibility3Title || "" }}></strong> <span dangerouslySetInnerHTML={{ __html: m.eligibility3Desc || "" }}></span></li>
          <li><strong dangerouslySetInnerHTML={{ __html: m.eligibility4Title || "" }}></strong> <span dangerouslySetInnerHTML={{ __html: m.eligibility4Desc || "" }}></span></li>
        </ul>
        <div className="mt-4 p-4 rounded-xl bg-indigo-50 border border-indigo-100">
          <p className="text-sm text-indigo-900 font-bold mb-1" dangerouslySetInnerHTML={{ __html: m.eligibilityBoxTitle || "" }}></p>
          <p className="text-xs text-indigo-800" dangerouslySetInnerHTML={{ __html: m.eligibilityBoxDesc || "" }}></p>
        </div>
      </div>

      <MethodologyRules lang={lang as any} />

      {/* Detailed Methodology Section */}
      <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
        <h2 className="text-xl font-extrabold text-[#0F172A] mb-6" dangerouslySetInnerHTML={{ __html: m.indicatorsTitle || "" }}></h2>
        
        {/* Pillar I */}
        <div className="mb-8">
          <h3 className="text-lg font-bold text-[#0F172A] mb-4" style={{ color: PILLARS[0].color }} dangerouslySetInnerHTML={{ __html: m.pillar1Title || "" }}></h3>
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind1Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K1 = ln(1 + (10*P1 + 7*P2 + 5*P3 + 3*P4 + 2*P5 + 1*P6) / TA)</code>
              <p className="text-sm text-slate-600 mb-2" dangerouslySetInnerHTML={{ __html: m.ind1Desc || "" }}></p>
              <ul className="text-sm text-slate-500 list-disc pl-5 space-y-1">
                <li dangerouslySetInnerHTML={{ __html: m.ind1L1 || "" }}></li>
                <li dangerouslySetInnerHTML={{ __html: m.ind1L2 || "" }}></li>
                <li dangerouslySetInnerHTML={{ __html: m.ind1L3 || "" }}></li>
                <li dangerouslySetInnerHTML={{ __html: m.ind1L4 || "" }}></li>
                <li dangerouslySetInnerHTML={{ __html: m.ind1L5 || "" }}></li>
                <li dangerouslySetInnerHTML={{ __html: m.ind1L6 || "" }}></li>
                <li dangerouslySetInnerHTML={{ __html: m.ind1L7 || "" }}></li>
              </ul>
            </div>
            
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind2Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K2 = ln(1 + C / TA)</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind2Desc || "" }}></p>
            </div>

            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind3Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K3 = 100 * P_top10 / PALL</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind3Desc || "" }}></p>
            </div>

            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind4Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K4 = ln(1 + PALL / TA)</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind4Desc || "" }}></p>
            </div>
          </div>
        </div>

        {/* Pillar II */}
        <div className="mb-8">
          <h3 className="text-lg font-bold text-[#0F172A] mb-4" style={{ color: PILLARS[1].color }} dangerouslySetInnerHTML={{ __html: m.pillar2Title || "" }}></h3>
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind5Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K5 = 100 * P_OA / PALL</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind5Desc || "" }}></p>
            </div>
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind6Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K6 = 100 - min(100, 100 * (3*R + 2*D + U) / P_total)</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind6Desc || "" }}></p>
            </div>
          </div>
        </div>

        {/* Pillar III */}
        <div className="mb-8">
          <h3 className="text-lg font-bold text-[#0F172A] mb-4" style={{ color: PILLARS[2].color }} dangerouslySetInnerHTML={{ __html: m.pillar3Title || "" }}></h3>
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind7Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K7 = 100 * P_IND / PALL</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind7Desc || "" }}></p>
            </div>
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind8Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K8 = ln(1 + 9*A1 + 5*A2 + 3*A3)</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind8Desc || "" }}></p>
            </div>
          </div>
        </div>

        {/* Pillar IV */}
        <div className="mb-8">
          <h3 className="text-lg font-bold text-[#0F172A] mb-4" style={{ color: PILLARS[3].color }} dangerouslySetInnerHTML={{ __html: m.pillar4Title || "" }}></h3>
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind9Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K9 = ln(1 + P_MO) * 100 * P_MO / PALL</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind9Desc || "" }}></p>
            </div>
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind10Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K10 = ln(1 + P_XOR) * 100 * P_XOR / PALL</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind10Desc || "" }}></p>
            </div>
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind11Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K11 = ln(1 + P_TOP) * 100 * P_TOP / PALL</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind11Desc || "" }}></p>
            </div>
          </div>
        </div>

        {/* Pillar V */}
        <div>
          <h3 className="text-lg font-bold text-[#0F172A] mb-4" style={{ color: PILLARS[4].color }} dangerouslySetInnerHTML={{ __html: m.pillar5Title || "" }}></h3>
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind12Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K12 = Email SPF/DMARC (25) + IPv6 (15) + TLS A/A+ (20) + DNSSEC (15) + HSTS/CSP (10) + OpenDOAR/ROAR (15)</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind12Desc || "" }}></p>
            </div>
            <div className="p-4 rounded-xl bg-[#F8FAFC] border border-slate-100">
              <h4 className="font-bold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.ind13Title || "" }}></h4>
              <code className="block bg-[#1E293B] text-emerald-400 p-2 rounded-lg text-xs font-mono mb-2">K13 = ROR completeness (25) + ORCID share (30) + DOI share (20) + ROR in affiliation (25)</code>
              <p className="text-sm text-slate-600" dangerouslySetInnerHTML={{ __html: m.ind13Desc || "" }}></p>
            </div>
          </div>
        </div>
      </div>

      {/* Full IT Subjects List */}
      <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mt-8">
        <h2 className="text-xl font-extrabold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.subjectsTitle || "" }}></h2>
        <p className="text-sm text-slate-500 mb-6" dangerouslySetInnerHTML={{ __html: m.subjectsDesc || "" }}></p>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {[
            // openalex_probe/results/it_subfields.json bilan bir xil (pipeline shu ro'yxatni ishlatadi)
            { id: "1702", name: "Artificial Intelligence", name_uz: "Sun'iy intellekt", name_en: "Artificial Intelligence", name_ru: "Искусственный интеллект", level: 1 },
            { id: "1703", name: "Computational Theory and Mathematics", name_uz: "Hisoblash nazariyasi va matematikasi", name_en: "Computational Theory and Mathematics", name_ru: "Теория вычислений и математика", level: 1 },
            { id: "1704", name: "Computer Graphics and Computer-Aided Design", name_uz: "Kompyuter grafikasi va avtomatlashtirilgan loyihalash", name_en: "Computer Graphics and Computer-Aided Design", name_ru: "Компьютерная графика и САПР", level: 1 },
            { id: "1705", name: "Computer Networks and Communications", name_uz: "Kompyuter tarmoqlari va aloqa", name_en: "Computer Networks and Communications", name_ru: "Компьютерные сети и коммуникации", level: 1 },
            { id: "1706", name: "Computer Science Applications", name_uz: "Kompyuter fanlarining amaliy qo'llanilishi", name_en: "Computer Science Applications", name_ru: "Прикладная информатика", level: 1 },
            { id: "1707", name: "Computer Vision and Pattern Recognition", name_uz: "Kompyuter ko'rish va obrazlarni tanish", name_en: "Computer Vision and Pattern Recognition", name_ru: "Компьютерное зрение и распознавание образов", level: 1 },
            { id: "1708", name: "Hardware and Architecture", name_uz: "Apparat ta'minoti va arxitektura", name_en: "Hardware and Architecture", name_ru: "Аппаратное обеспечение и архитектура", level: 1 },
            { id: "1709", name: "Human-Computer Interaction", name_uz: "Inson-kompyuter o'zaro ta'siri", name_en: "Human-Computer Interaction", name_ru: "Взаимодействие человека и компьютера", level: 1 },
            { id: "1710", name: "Information Systems", name_uz: "Axborot tizimlari", name_en: "Information Systems", name_ru: "Информационные системы", level: 1 },
            { id: "1711", name: "Signal Processing", name_uz: "Signallarga ishlov berish", name_en: "Signal Processing", name_ru: "Обработка сигналов", level: 1 },
            { id: "1712", name: "Software", name_uz: "Dasturiy ta'minot", name_en: "Software", name_ru: "Программное обеспечение", level: 1 },
            { id: "1802", name: "Information Systems and Management", name_uz: "Axborot tizimlari va boshqaruv", name_en: "Information Systems and Management", name_ru: "Информационные системы и менеджмент", level: 2 },
            { id: "1804", name: "Statistics, Probability and Uncertainty", name_uz: "Statistika, ehtimollik va noaniqlik", name_en: "Statistics, Probability and Uncertainty", name_ru: "Статистика, вероятность и неопределённость", level: 2 },
            { id: "2206", name: "Computational Mechanics", name_uz: "Hisoblash mexanikasi", name_en: "Computational Mechanics", name_ru: "Вычислительная механика", level: 2 },
            { id: "2208", name: "Electrical and Electronic Engineering", name_uz: "Elektr va elektronika muhandisligi", name_en: "Electrical and Electronic Engineering", name_ru: "Электротехника и электроника", level: 2 },
            { id: "2605", name: "Computational Mathematics", name_uz: "Hisoblash matematikasi", name_en: "Computational Mathematics", name_ru: "Вычислительная математика", level: 2 },
            { id: "2718", name: "Health Informatics", name_uz: "Tibbiyot informatikasi", name_en: "Health Informatics", name_ru: "Медицинская информатика", level: 2 },
          ].map((subj) => (
            <div key={subj.id} className={`flex items-start gap-3 p-3 rounded-xl ${subj.level === 0 ? 'bg-blue-50 border border-blue-200' : subj.level === 1 ? 'bg-slate-50 border border-slate-100' : 'bg-white border border-slate-100'}`}>
              <div className={`mt-0.5 w-2 h-2 rounded-full shrink-0 ${subj.level === 0 ? 'bg-blue-600' : subj.level === 1 ? 'bg-slate-400' : 'bg-slate-300'}`} />
              <div>
                <div className="text-sm font-bold text-[#0F172A] leading-tight">{lang === "EN" ? subj.name_en : lang === "RU" ? subj.name_ru : subj.name_uz}</div>
                <div className="text-[11px] text-slate-400 font-mono">{subj.id} · {subj.name}</div>
              </div>
            </div>
          ))}
        </div>
        <p className="text-xs text-slate-400 mt-4" dangerouslySetInnerHTML={{ __html: m.subjectsNote || "" }}></p>
      </div>

      {/* Data Sources Section */}
      <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mt-8">
        <h2 className="text-xl font-extrabold text-[#0F172A] mb-2" dangerouslySetInnerHTML={{ __html: m.sourcesTitle || "" }}></h2>
        <p className="text-sm text-slate-500 mb-6" dangerouslySetInnerHTML={{ __html: m.sourcesDesc || "" }}></p>
        <div className="space-y-5">

          {/* OpenAlex */}
          <div className="p-5 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-xl bg-blue-100 flex items-center justify-center text-[#2563EB] font-black text-sm">OA</div>
              <div>
                <h3 className="font-extrabold text-[#0F172A] text-base">OpenAlex</h3>
                <a href="https://openalex.org" target="_blank" rel="noreferrer" className="text-xs text-blue-600 hover:underline">openalex.org</a>
              </div>
            </div>
            <p className="text-sm text-slate-600 mb-3" dangerouslySetInnerHTML={{ __html: m.source1Desc || "" }}></p>
            <div className="flex flex-wrap gap-2">
              {["PALL", "C", "TA", "P1 (Top 1%)", "P2 (Top 2-10%)", "P_top10", "P_OA", "P_IND", "P_MO", "P_XOR", "P_TOP", "ORCID / DOI share"].map(tag => (
                <span key={tag} className="px-2 py-1 rounded-full bg-blue-50 border border-blue-100 text-[11px] font-semibold text-blue-700">{tag}</span>
              ))}
            </div>
          </div>

          {/* SCImago */}
          <div className="p-5 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-100 flex items-center justify-center text-emerald-700 font-black text-sm">SJR</div>
              <div>
                <h3 className="font-extrabold text-[#0F172A] text-base">SCImago Journal Rank (SJR)</h3>
                <a href="https://www.scimagojr.com" target="_blank" rel="noreferrer" className="text-xs text-emerald-600 hover:underline">scimagojr.com</a>
              </div>
            </div>
            <p className="text-sm text-slate-600 mb-3" dangerouslySetInnerHTML={{ __html: m.source2Desc || "" }}></p>
            <div className="flex flex-wrap gap-2">
              {["P3 (Q1)", "P4 (Q2)", "P5 (Q3)", "P6 (Q4)"].map(tag => (
                <span key={tag} className="px-2 py-1 rounded-full bg-emerald-50 border border-emerald-100 text-[11px] font-semibold text-emerald-700">{tag}</span>
              ))}
            </div>
          </div>

          {/* CA-IT Rank web-skaneri */}
          <div className="p-5 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-xl bg-purple-100 flex items-center justify-center text-purple-700 font-black text-sm">NET</div>
              <div>
                <h3 className="font-extrabold text-[#0F172A] text-base">{lang === "EN" ? "CA-IT Rank web scanner" : lang === "RU" ? "Веб-сканер CA-IT Rank" : "CA-IT Rank web-skaneri"}</h3>
                <span className="text-xs text-purple-600 font-mono">catrank/connectors/webscan.py</span>
              </div>
            </div>
            <p className="text-sm text-slate-600 mb-3" dangerouslySetInnerHTML={{ __html: m.source3Desc || "" }}></p>
            <div className="flex flex-wrap gap-2">
              {["MX / SPF / DMARC", "IPv6", "TLS A/A+", "DNSSEC", "HSTS / CSP"].map(tag => (
                <span key={tag} className="px-2 py-1 rounded-full bg-purple-50 border border-purple-100 text-[11px] font-semibold text-purple-700">{tag}</span>
              ))}
            </div>
          </div>

          {/* OpenDOAR / ROAR */}
          <div className="p-5 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-xl bg-amber-100 flex items-center justify-center text-amber-700 font-black text-sm">REP</div>
              <div>
                <h3 className="font-extrabold text-[#0F172A] text-base">OpenDOAR / ROAR</h3>
                <span className="text-xs text-amber-600">opendoar.org · roar.eprints.org</span>
              </div>
            </div>
            <p className="text-sm text-slate-600 mb-3" dangerouslySetInnerHTML={{ __html: m.source4Desc || "" }}></p>
            <div className="flex flex-wrap gap-2">
              {["Institutional repository", "OAI-PMH"].map(tag => (
                <span key={tag} className="px-2 py-1 rounded-full bg-amber-50 border border-amber-100 text-[11px] font-semibold text-amber-700">{tag}</span>
              ))}
            </div>
          </div>

          {/* Retraction Watch / DOAJ / DBLP */}
          <div className="p-5 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-xl bg-slate-200 flex items-center justify-center text-slate-700 font-black text-sm">INT</div>
              <div>
                <h3 className="font-extrabold text-[#0F172A] text-base">Retraction Watch · DOAJ · DBLP</h3>
                <span className="text-xs text-slate-500">retractionwatch.com · doaj.org · dblp.org</span>
              </div>
            </div>
            <p className="text-sm text-slate-600 mb-3" dangerouslySetInnerHTML={{ __html: m.source7Desc || "" }}></p>
            <div className="flex flex-wrap gap-2">
              {["R (Retracted)", "D (Delisted)", "U (Unindexed)"].map(tag => (
                <span key={tag} className="px-2 py-1 rounded-full bg-slate-100 border border-slate-200 text-[11px] font-semibold text-slate-700">{tag}</span>
              ))}
            </div>
          </div>

          {/* ICPC / CTFtime */}
          <div className="p-5 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-xl bg-rose-100 flex items-center justify-center text-rose-700 font-black text-sm">CTF</div>
              <div>
                <h3 className="font-extrabold text-[#0F172A] text-base">ICPC & CTFtime</h3>
                <span className="text-xs text-rose-600">icpc.global / ctftime.org</span>
              </div>
            </div>
            <p className="text-sm text-slate-600 mb-3" dangerouslySetInnerHTML={{ __html: m.source5Desc || "" }}></p>
            <div className="flex flex-wrap gap-2">
              {["ICPC World Finals", "ICPC Northern Eurasia", "CTFtime Top-500"].map(tag => (
                <span key={tag} className="px-2 py-1 rounded-full bg-rose-50 border border-rose-100 text-[11px] font-semibold text-rose-700">{tag}</span>
              ))}
            </div>
          </div>

          {/* ROR */}
          <div className="p-5 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-xl bg-teal-100 flex items-center justify-center text-teal-700 font-black text-sm">ROR</div>
              <div>
                <h3 className="font-extrabold text-[#0F172A] text-base">ROR (Research Organization Registry)</h3>
                <a href="https://ror.org" target="_blank" rel="noreferrer" className="text-xs text-teal-600 hover:underline">ror.org</a>
              </div>
            </div>
            <p className="text-sm text-slate-600 mb-3" dangerouslySetInnerHTML={{ __html: m.source6Desc || "" }}></p>
            <div className="flex flex-wrap gap-2">
              {["Organization ID", "ROR_completeness", "OpenAlex Link"].map(tag => (
                <span key={tag} className="px-2 py-1 rounded-full bg-teal-50 border border-teal-100 text-[11px] font-semibold text-teal-700">{tag}</span>
              ))}
            </div>
          </div>

        </div>
      </div>

    </div>
  );
}

function OpenDataPage() {
  const { lang } = useApp();
  return <OpenDataView lang={lang as any} />;
}

function AboutPage() {
  const { lang, go } = useApp();
  return <AboutView lang={lang as any} go={(p) => go(p)} />;
}

// 9. CONTACT PAGE
// ─────────────────────────────────────────────────────────────────────────────
function ContactPage() {
  const { t, lang } = useApp();
  const L = (uz: string, en: string, ru: string) => (lang === "EN" ? en : lang === "RU" ? ru : uz);
  const [form, setForm] = useState({ name: "", email: "", uni: "", message: "" });
  const [draft, setDraft] = useState<string>("");
  const [copied, setCopied] = useState(false);

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }));

  const buildDraft = () =>
    [
      L("CA-IT Rank — affiliatsiyani tuzatish talabnomasi", "CA-IT Rank — affiliation correction request", "CA-IT Rank — заявка на исправление аффилиации"),
      "",
      `${t.contact.nameLabel}: ${form.name}`,
      `${t.contact.emailLabel}: ${form.email}`,
      `${t.contact.uniLabel}: ${form.uni}`,
      "",
      `${t.contact.messageLabel}:`,
      form.message,
      "",
      `${L("Sana", "Date", "Дата")}: ${new Date().toISOString().slice(0, 10)}`,
    ].join("\n");

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 pt-24 pb-12">
      <PageHeader
        tag="Affiliation Audit"
        title={t.contact.title}
        sub={t.contact.subtitle}
      />

      <div className="mb-6 p-5 rounded-2xl bg-[#EFF6FF] border border-[#BFDBFE]">
        <p className="text-sm font-bold text-[#1E40AF] mb-1.5 flex items-center gap-2">
          <Info size={16} />
          {L("Rasmiy murojaat tartibi", "Official appeal procedure", "Официальный порядок обращения")}
        </p>
        <p className="text-xs text-[#1E3A8A] leading-relaxed">
          {L(
            "Nizomga muvofiq o'lchov natijasiga e'tiroz universitet kabineti orqali qabul qilinadi va dalil sifatida faqat ochiq manbadagi yozuvga havola qilinadi (OpenAlex, ROR, DOI). Kabinet hali ishga tushirilmagan, shuning uchun quyidagi shakl xabarni avtomatik yubormaydi — u talabnoma matnini tayyorlab beradi.",
            "Under the regulation, objections to a measurement are submitted through the university cabinet, citing only open-source records as evidence (OpenAlex, ROR, DOI). The cabinet is not yet live, so the form below does not send anything automatically — it prepares the request text for you.",
            "Согласно Положению, возражения по измерению подаются через кабинет университета со ссылкой только на открытые источники (OpenAlex, ROR, DOI). Кабинет ещё не запущен, поэтому форма ниже ничего не отправляет автоматически — она готовит текст заявки."
          )}
        </p>
      </div>

      <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setDraft(buildDraft());
            setCopied(false);
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-xs font-bold text-[#0F172A] mb-1.5">{t.contact.nameLabel}</label>
            <input required type="text" value={form.name} onChange={set("name")} className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-[#2563EB]" />
          </div>
          <div>
            <label className="block text-xs font-bold text-[#0F172A] mb-1.5">{t.contact.emailLabel}</label>
            <input required type="email" value={form.email} onChange={set("email")} className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-[#2563EB]" />
          </div>
          <div>
            <label className="block text-xs font-bold text-[#0F172A] mb-1.5">{t.contact.uniLabel}</label>
            <input required type="text" value={form.uni} onChange={set("uni")} className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-[#2563EB]" />
          </div>
          <div>
            <label className="block text-xs font-bold text-[#0F172A] mb-1.5">{t.contact.messageLabel}</label>
            <textarea rows={4} required value={form.message} onChange={set("message")} className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-[#2563EB]"></textarea>
          </div>
          <button
            type="submit"
            className="w-full py-3.5 rounded-xl bg-[#2563EB] text-white font-bold text-sm hover:bg-[#1D4ED8] transition-all cursor-pointer"
          >
            {L("Talabnoma matnini tayyorlash", "Prepare request text", "Подготовить текст заявки")}
          </button>
        </form>

        {draft && (
          <div className="mt-6 p-5 rounded-2xl bg-[#F8FAFC] border border-slate-200">
            <div className="flex items-center justify-between gap-3 mb-2">
              <p className="text-xs font-bold text-slate-500 uppercase tracking-widest">{L("Tayyor talabnoma", "Prepared request", "Готовая заявка")}</p>
              <button
                type="button"
                onClick={() => { navigator.clipboard?.writeText(draft).then(() => setCopied(true)).catch(() => setCopied(false)); }}
                className="inline-flex items-center gap-1.5 text-xs font-bold px-3 py-1.5 rounded-lg bg-white border border-slate-200 hover:bg-slate-50 cursor-pointer"
              >
                {copied ? <Check size={13} className="text-emerald-600" /> : <Copy size={13} />}
                {copied ? L("Nusxalandi", "Copied", "Скопировано") : L("Nusxalash", "Copy", "Копировать")}
              </button>
            </div>
            <pre className="text-xs text-slate-700 whitespace-pre-wrap font-sans leading-relaxed">{draft}</pre>
            <p className="text-[11px] text-amber-700 mt-3">
              {L(
                "Rasmiy elektron manzil e'lon qilingunga qadar ushbu matnni bo'lim bilan mavjud aloqa kanali orqali yuboring.",
                "Until the official e-mail address is published, send this text through an existing contact channel of the department.",
                "До публикации официального адреса отправьте этот текст по имеющемуся каналу связи с отделом."
              )}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// 10. SIGN IN / CABINET PAGE
// ─────────────────────────────────────────────────────────────────────────────
function SignInPage() {
  const { go, lang } = useApp();
  const L = (uz: string, en: string, ru: string) => (lang === "EN" ? en : lang === "RU" ? ru : uz);

  const planned = [
    L("Universitetga bog'langan nashrlar ro'yxatini ko'rish va noto'g'ri bog'lanishni belgilash",
      "Reviewing the list of publications linked to the university and flagging incorrect links",
      "Просмотр списка публикаций, привязанных к университету, и отметка неверных связей"),
    L("Dastlabki natijalar bilan yakuniy e'londan oldin tanishish",
      "Reviewing preliminary results before final publication",
      "Ознакомление с предварительными результатами до финальной публикации"),
    L("O'lchov natijasiga e'tiroz (murojaat) yuborish va javobni kuzatish",
      "Submitting an objection to a measurement and tracking the response",
      "Подача возражения по измерению и отслеживание ответа"),
    L("Talabalar, professor-o'qituvchilar va IT bakalavr dasturlari sonini tasdiqlovchi hujjat bilan kiritish (ball hisobiga kirmaydi, profilda manbasi bilan ko'rsatiladi)",
      "Submitting student, academic staff and IT bachelor programme counts with supporting documents (not used in scoring; shown on the profile with the source)",
      "Внесение численности студентов, ППС и IT-программ бакалавриата с подтверждающими документами (не входит в баллы; показывается в профиле с источником)"),
    L("Universitetning ochiq ma'lumotlar paketini yuklab olish",
      "Downloading the university's open data package",
      "Загрузка пакета открытых данных университета"),
  ];

  return (
    <div className="max-w-xl mx-auto px-4 pt-28 pb-16">
      <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-lg">
        <div className="text-center">
          <Logo sm />
          <h2 className="text-xl font-extrabold text-[#0F172A] mt-4 mb-1">
            {L("Universitet kabineti", "University cabinet", "Кабинет университета")}
          </h2>
          <span className="inline-flex items-center gap-1.5 mt-1 text-[11px] font-bold px-3 py-1 rounded-full bg-amber-50 text-amber-700 border border-amber-200">
            <Clock size={12} />
            {L("Ishlab chiqilmoqda", "Under development", "В разработке")}
          </span>
        </div>

        <p className="text-sm text-[#475569] leading-relaxed mt-5">
          {L(
            "Kabinet hali ishga tushirilmagan. U ishga tushgach, universitet vakillari institutsional elektron pochta orqali ro'yxatdan o'tadi va quyidagi imkoniyatlarga ega bo'ladi:",
            "The cabinet is not live yet. Once it launches, university representatives will register with an institutional e-mail address and will be able to:",
            "Кабинет ещё не запущен. После запуска представители университета будут регистрироваться по институциональной почте и смогут:"
          )}
        </p>
        <ul className="mt-4 space-y-2">
          {planned.map((p, i) => (
            <li key={i} className="flex items-start gap-2 text-sm text-[#0F172A]">
              <Check size={15} className="text-[#2563EB] mt-0.5 shrink-0" />
              <span>{p}</span>
            </li>
          ))}
        </ul>

        <div className="mt-6 p-4 rounded-2xl bg-[#F8FAFC] border border-slate-200">
          <p className="text-xs text-slate-600 leading-relaxed">
            {L(
              "Shu paytgacha barcha natijalar, xom qiymatlar va nashrlar ro'yxati kabinetsiz, ochiq ma'lumotlar bo'limidan yuklab olinadi. Bog'lanishdagi xatolikni hozir ham xabar qilish mumkin.",
              "Until then, all results, raw values and publication lists can be downloaded without a cabinet from the open data section. Linking errors can already be reported now.",
              "До этого все результаты, исходные значения и списки публикаций доступны без кабинета в разделе открытых данных. О ошибках привязки можно сообщить уже сейчас."
            )}
          </p>
          <div className="flex flex-wrap gap-2 mt-3">
            <button onClick={() => go("contact")} className="inline-flex items-center gap-1.5 text-xs font-bold px-3.5 py-2 rounded-lg bg-[#2563EB] text-white hover:bg-[#1D4ED8] cursor-pointer">
              <Mail size={13} />
              {L("Xatolik haqida xabar berish", "Report a linking error", "Сообщить об ошибке привязки")}
            </button>
            <button onClick={() => go("opendata")} className="inline-flex items-center gap-1.5 text-xs font-bold px-3.5 py-2 rounded-lg bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 cursor-pointer">
              <Database size={13} />
              {L("Ochiq ma'lumotlar", "Open data", "Открытые данные")}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// MAIN APP ROOT
// ─────────────────────────────────────────────────────────────────────────────

function ComparePage() {
  const { t, lang, pinned, togglePin, clearPins, go } = useApp();
  const [linkCopied, setLinkCopied] = useState(false);
  const unis = useMemo(() => UNIVERSITIES.filter(u => pinned.includes(u.id)), [pinned]);
  useEffect(() => { setLinkCopied(false); }, [pinned]);

  // Grafik kalitlari ROR ID bo'yicha; qisqa nomlar takrorlansa (NU, KU, TU...) belgi aniqlashtiriladi
  const labelOf = useMemo(() => {
    const out: Record<string, string> = {};
    const count = (key: (u: University) => string) => {
      const c: Record<string, number> = {};
      unis.forEach(u => { c[key(u)] = (c[key(u)] || 0) + 1; });
      return c;
    };
    const byShort = count(u => u.short);
    const byShortCc = count(u => `${u.short} (${u.countryCode})`);
    unis.forEach(u => {
      let l = u.short;
      if (byShort[l] > 1) l = `${u.short} (${u.countryCode})`;
      if (byShortCc[l] > 1) l = `${u.short} #${u.rank}`;
      out[u.id] = l;
    });
    return out;
  }, [unis]);

  const radarData = useMemo(() => PILLARS.map((p, i) => {
    const row: any = { pillar: lang === "EN" ? p.name_en : lang === "RU" ? p.name_ru : p.name_uz };
    unis.forEach(u => {
      row[u.id] = u.p[i];
    });
    return row;
  }), [unis, lang]);

  const lineChartData = useMemo(() => {
    const years = [2021, 2022, 2023, 2024, 2025];
    return years.map(y => {
      const rowPubs: any = { year: y };
      const rowCits: any = { year: y };
      
      let totalPubs = 0;
      let totalCits = 0;
      unis.forEach(u => {
        const yData = researchByYear(u.id).rows.find(d => d.year === y);
        const pubs = yData ? yData.publications : null;
        const cits = yData ? yData.citations : null;
        rowPubs[u.id] = pubs;
        rowCits[u.id] = cits;
        totalPubs += pubs || 0;
        totalCits += cits || 0;
      });
      rowPubs['Total'] = totalPubs;
      rowCits['Total'] = totalCits;
      return { year: y, pubs: rowPubs, cits: rowCits };
    });
  }, [unis]);

  const metricsData = useMemo(() => {
    return unis.map(u => {
      const p_oa_percent = u.metrics.PALL > 0 ? (u.metrics.P_OA / u.metrics.PALL) * 100 : 0;
      return {
        name: labelOf[u.id],
        openAccess: parseFloat(p_oa_percent.toFixed(1)),
        pall: u.metrics.PALL || 0,
        citations: u.metrics.C || 0,
      };
    });
  }, [unis, labelOf]);

  if (unis.length < 2) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12 flex flex-col items-center justify-center min-h-[60vh]">
        <Scale size={48} className="text-slate-300 mb-4" />
        <h2 className="text-xl font-bold text-slate-800 mb-2">{lang === "EN" ? "Not enough universities to compare" : lang === "RU" ? "Недостаточно университетов для сравнения" : "Taqqoslash uchun yetarli ma'lumot yo'q"}</h2>
        <p className="text-slate-500 mb-6 text-center max-w-md">{lang === "EN" ? "Pin at least 2 universities in the rankings table to compare them (up to 6)." : lang === "RU" ? "Закрепите в рейтинге не менее 2 университетов (до 6), чтобы сравнить их." : "Solishtirish uchun reyting jadvalidan kamida 2 ta (ko'pi bilan 6 ta) universitetni pin tugmasi bilan belgilang."}</p>
        <button
          onClick={() => go("rankings")}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[#2563EB] text-white text-sm font-bold hover:bg-[#1D4ED8] transition-colors cursor-pointer"
        >
          <BarChart2 size={16} />
          {lang === "EN" ? "Go to rankings" : lang === "RU" ? "Перейти к рейтингу" : "Reytingga o'tish"}
        </button>
      </div>
    );
  }

  const COLORS = ["#2563EB", "#F59E0B", "#14B8A6", "#7C3AED", "#EC4899", "#8B5CF6"];

  const pubChartData = lineChartData.map(d => ({ year: d.year, ...d.pubs }));
  const citChartData = lineChartData.map(d => ({ year: d.year, ...d.cits }));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
        <PageHeader 
          tag="COMPARE" 
          title={t.nav.compare} 
          sub={t.analytics.compareSelected}
        />
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => {
              const ids = unis.map((u) => u.id).join(",");
              window.open(`${window.location.pathname}?pdf_mode=compare&ids=${ids}&lang=${lang}&print=1`, "_blank", "noopener");
            }}
            title={lang === "EN" ? "Opens a print-ready A4 report — save it as PDF from the browser print dialog" : lang === "RU" ? "Откроется отчёт A4 для печати — сохраните его как PDF в диалоге печати браузера" : "Chop etishga tayyor A4 hisobot ochiladi — brauzerning chop etish oynasidan PDF sifatida saqlang"}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-[#0F172A] hover:bg-[#1E293B] text-white rounded-full text-sm font-bold transition-colors cursor-pointer"
          >
            <FileText size={16} />
            {lang === "EN" ? "Comparison report (PDF)" : lang === "RU" ? "Отчёт о сравнении (PDF)" : "Taqqoslash hisoboti (PDF)"}
          </button>
          <button
            onClick={() => {
              const ids = unis.map((u) => u.id).join(",");
              const url = `${window.location.origin}${window.location.pathname}?page=compare&ids=${ids}`;
              navigator.clipboard?.writeText(url).then(() => setLinkCopied(true)).catch(() => setLinkCopied(false));
            }}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-white border border-slate-200 hover:bg-slate-50 text-slate-700 rounded-full text-sm font-bold transition-colors cursor-pointer"
          >
            {linkCopied ? <Check size={16} className="text-emerald-600" /> : <Share2 size={16} />}
            {linkCopied
              ? (lang === "EN" ? "Link copied" : lang === "RU" ? "Ссылка скопирована" : "Havola nusxalandi")
              : (lang === "EN" ? "Copy link" : lang === "RU" ? "Копировать ссылку" : "Havolani nusxalash")}
          </button>
          <button
            onClick={() => {
              clearPins();
              go("rankings");
            }}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-red-50 hover:bg-red-100 text-red-600 rounded-full text-sm font-bold transition-colors cursor-pointer"
          >
            <X size={16} />
            {lang === "UZ" ? "Barchasini tozalash" : lang === "RU" ? "Очистить все" : "Clear All"}
          </button>
        </div>
      </div>

      {/* Selected Universities Legend */}
      <div className="flex flex-wrap gap-3 mb-8">
        {unis.map((u, i) => (
          <div key={u.id} className="flex items-center gap-2 bg-white px-3 py-2 rounded-xl border border-[rgba(15,23,42,0.08)] shadow-xs">
            <div className="w-3 h-3 rounded-full" style={{ backgroundColor: COLORS[i % COLORS.length] }}></div>
            <span className="font-bold text-sm" style={{ color: COLORS[i % COLORS.length] }}>{labelOf[u.id]}</span>
            <span className="text-sm text-slate-500 font-medium whitespace-nowrap hidden sm:inline-block">- {u.name}</span>
          </div>
        ))}
      </div>
      
      {/* Visual Charts */}
      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col items-center">
          <div className="w-full text-left mb-6">
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{lang === "UZ" ? "Ustunlar bo'yicha qamrov (Radar)" : lang === "RU" ? "Радарное сравнение" : "Radar Comparison"}</h3>
            <p className="text-xs text-[#64748B]">{lang === "UZ" ? "5 ta ustun bo'yicha umumiy holat" : lang === "RU" ? "Общая картина по 5 направлениям" : "Overall performance shape across 5 pillars"}</p>
          </div>
          <div className="w-full max-w-md aspect-square">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData} outerRadius="70%">
                <PolarGrid stroke="#E2E8F0" />
                <PolarAngleAxis dataKey="pillar" tick={{ fill: "#64748B", fontSize: 11, fontWeight: 600 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <Tooltip content={<CustomTooltip />} />
                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '20px' }} />
                {unis.map((u, i) => (
                  <Radar 
                    key={u.id}
                    name={labelOf[u.id]}
                    dataKey={u.id}
                    stroke={COLORS[i % COLORS.length]}
                    fill={COLORS[i % COLORS.length]}
                    fillOpacity={0.15}
                  />
                ))}
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{lang === "UZ" ? "Ustunlar bo'yicha ko'rsatkichlar (Bar)" : "Pillar Comparison"}</h3>
            <p className="text-xs text-[#64748B] mb-6">{lang === "UZ" ? "Har bir universitetning 5 ta ustun bo'yicha 100 ballik shkaladagi natijasi" : "Performance of each university across 5 pillars"}</p>
          </div>
          <div className="h-[300px] w-full mt-auto">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={radarData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="pillar" axisLine={false} tickLine={false} tick={{ fill: "#64748B", fontSize: 11, fontWeight: 600 }} dy={10} />
                <YAxis axisLine={false} tickLine={false} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip
                  cursor={{ fill: '#F8FAFC' }}
                  contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                  itemStyle={{ fontSize: '12px', fontWeight: 600 }}
                />
                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '20px' }} />
                {unis.map((u, i) => (
                  <Bar key={u.id} dataKey={u.id} name={labelOf[u.id]} fill={COLORS[i % COLORS.length]} radius={[4, 4, 0, 0]} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Historical Trend Charts */}
      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{lang === "UZ" ? "IT Nashrlar dinamikasi (2021-2025)" : "IT Publications Trend"}</h3>
            <p className="text-xs text-[#64748B] mb-6">{lang === "UZ" ? "Universitetlarning yillar bo'yicha e'lon qilgan nashrlari" : "Publications published by year"}</p>
          </div>
          <div className="h-[250px] w-full mt-auto">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={pubChartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="year" axisLine={false} tickLine={false} tick={{ fill: "#64748B", fontSize: 11, fontWeight: 600 }} dy={10} />
                <YAxis yAxisId="left" axisLine={false} tickLine={false} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                  itemStyle={{ fontSize: '12px', fontWeight: 600 }}
                  labelStyle={{ fontSize: '12px', color: '#64748B', marginBottom: '4px' }}
                />
                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                {unis.map((u, i) => (
                  <Line 
                    yAxisId="left"
                    key={`pub-${u.id}`} 
                    type="monotone" 
                    dataKey={u.id}
                    name={labelOf[u.id]}
                    stroke={COLORS[i % COLORS.length]} 
                    strokeWidth={3}
                    dot={{ r: 4, strokeWidth: 2 }}
                    activeDot={{ r: 6, strokeWidth: 0 }}
                  />
                ))}
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{lang === "UZ" ? "IT Iqtiboslar dinamikasi (2021-2025)" : "IT Citations Trend"}</h3>
            <p className="text-xs text-[#64748B] mb-6">{lang === "UZ" ? "Universitetlarning yillar bo'yicha to'plagan iqtiboslari" : "Citations received by year"}</p>
          </div>
          <div className="h-[250px] w-full mt-auto">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={citChartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="year" axisLine={false} tickLine={false} tick={{ fill: "#64748B", fontSize: 11, fontWeight: 600 }} dy={10} />
                <YAxis yAxisId="left" axisLine={false} tickLine={false} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                  itemStyle={{ fontSize: '12px', fontWeight: 600 }}
                  labelStyle={{ fontSize: '12px', color: '#64748B', marginBottom: '4px' }}
                />
                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                {unis.map((u, i) => (
                  <Line 
                    yAxisId="left"
                    key={`cit-${u.id}`} 
                    type="monotone" 
                    dataKey={u.id}
                    name={labelOf[u.id]}
                    stroke={COLORS[i % COLORS.length]} 
                    strokeWidth={3}
                    dot={{ r: 4, strokeWidth: 2 }}
                    activeDot={{ r: 6, strokeWidth: 0 }}
                  />
                ))}
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* KPI Section — 3 side-by-side bar charts */}
      <div className="mb-8">
        <div className="flex flex-col lg:flex-row items-stretch gap-0">

          {/* Open Access % */}
          <div className="flex-1 p-6 rounded-3xl lg:rounded-r-none bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
            <div>
              <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{lang === "UZ" ? "Ochiq kirish (Open Access) ulushi" : "Open Access %"}</h3>
              <p className="text-xs text-[#64748B] mb-4">{lang === "UZ" ? "IT nashrlarning ochiq kirishga ega foizi" : "Share of OA among IT publications"}</p>
            </div>
            <div className="h-[200px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={metricsData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }} barSize={36}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: "#64748B", fontSize: 11, fontWeight: 600 }} dy={10} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fill: "#94A3B8", fontSize: 11 }} tickFormatter={(val) => `${val}%`} />
                  <Tooltip
                    cursor={{ fill: '#F8FAFC' }}
                    contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                    itemStyle={{ fontSize: '12px', fontWeight: 600 }}
                    formatter={(value) => [`${value}%`, 'Open Access']}
                  />
                  <Bar dataKey="openAccess" radius={[4, 4, 0, 0]}>
                    {metricsData.map((entry, index) => (
                      <Cell key={`cell-oa-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Arrow divider */}
          <div className="hidden lg:flex items-center justify-center w-10 shrink-0 bg-slate-50 border-y border-[rgba(15,23,42,0.08)]">
            <ChevronRight size={20} className="text-slate-400" />
          </div>

          {/* Total Publications */}
          <div className="flex-1 p-6 lg:rounded-none bg-white border border-[rgba(15,23,42,0.08)] border-l-0 border-r-0 lg:border-l-0 lg:border-r-0 shadow-xs flex flex-col justify-between">
            <div>
              <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{lang === "UZ" ? "Jami IT Nashrlar" : "Total IT Publications"}</h3>
              <p className="text-xs text-[#64748B] mb-4">{lang === "UZ" ? "2021-2025 yillardagi barcha IT nashrlari soni (PALL)" : "Total IT publications 2021-2025 (PALL)"}</p>
            </div>
            <div className="h-[200px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={metricsData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }} barSize={36}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: "#64748B", fontSize: 11, fontWeight: 600 }} dy={10} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                  <Tooltip
                    cursor={{ fill: '#F8FAFC' }}
                    contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                    itemStyle={{ fontSize: '12px', fontWeight: 600 }}
                    formatter={(value) => [value, lang === "UZ" ? "Nashrlar" : "Publications"]}
                  />
                  <Bar dataKey="pall" radius={[4, 4, 0, 0]}>
                    {metricsData.map((entry, index) => (
                      <Cell key={`cell-pall-${index}`} fill={COLORS[index % COLORS.length]} fillOpacity={0.85} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Arrow divider */}
          <div className="hidden lg:flex items-center justify-center w-10 shrink-0 bg-slate-50 border-y border-[rgba(15,23,42,0.08)]">
            <ChevronRight size={20} className="text-slate-400" />
          </div>

          {/* Total Citations */}
          <div className="flex-1 p-6 rounded-3xl lg:rounded-l-none bg-white border border-[rgba(15,23,42,0.08)] shadow-xs flex flex-col justify-between">
            <div>
              <h3 className="text-base font-extrabold text-[#0F172A] mb-1">{lang === "UZ" ? "Jami IT Iqtiboslar" : "Total IT Citations"}</h3>
              <p className="text-xs text-[#64748B] mb-4">{lang === "UZ" ? "2021-2025 yillardagi barcha IT nashrlarga to'plangan iqtiboslar (C)" : "Total citations to IT publications 2021-2025 (C)"}</p>
            </div>
            <div className="h-[200px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={metricsData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }} barSize={36}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: "#64748B", fontSize: 11, fontWeight: 600 }} dy={10} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                  <Tooltip
                    cursor={{ fill: '#F8FAFC' }}
                    contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                    itemStyle={{ fontSize: '12px', fontWeight: 600 }}
                    formatter={(value) => [value, lang === "UZ" ? "Iqtiboslar" : "Citations"]}
                  />
                  <Bar dataKey="citations" radius={[4, 4, 0, 0]}>
                    {metricsData.map((entry, index) => (
                      <Cell key={`cell-cit-${index}`} fill={COLORS[index % COLORS.length]} fillOpacity={0.7} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

        </div>
      </div>

      {/* Detailed Indicator Table */}
      <div className="bg-white rounded-3xl p-6 md:p-8 border border-[rgba(15,23,42,0.08)] shadow-xs overflow-x-auto mb-8">
        <h3 className="text-xl font-extrabold text-[#0F172A] mb-6">{t.analytics.indicatorBreakdown || "Batafsil Indikatorlar Kesimida"}</h3>
        <table className="w-full text-left border-collapse min-w-[600px]">
          <thead>
            <tr className="border-b-2 border-slate-100">
              <th className="p-3 text-xs font-bold text-slate-500 uppercase w-1/3">{t.methodology.indicatorsCount}</th>
              {unis.map((u, i) => (
                <th key={u.id} className="p-3 text-sm font-black min-w-[120px]" style={{ color: COLORS[i % COLORS.length] }}>
                  {labelOf[u.id]}
                  <div className="text-[10px] text-slate-400 font-medium mt-1">{t.rankings.colRank}: #{u.rank}</div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="text-sm">
            {INDICATORS.map(ind => (
              <tr key={ind.id} className="border-b border-slate-50 hover:bg-slate-50 transition-colors">
                <td className="p-3 font-medium">
                  <div className="flex flex-col gap-1">
                    <span className="text-[#0F172A]"><span className="font-bold text-[#2563EB] mr-1">{ind.id}</span> {lang === "EN" ? ind.name_en : lang === "RU" ? ind.name_ru : ind.name_uz}</span>
                    <span className="text-[10px] text-slate-400">{t.university.maxShort || "Max"}: {ind.max} {t.university.scoreUnit || "ball"}</span>
                  </div>
                </td>
                {unis.map((u, i) => {
                  const indKey = String(ind.id);
                  const val = u?.indicators ? (u.indicators as any)[indKey] : undefined;
                  return (
                    <td key={u.id} className="p-3 font-mono font-bold text-slate-700">
                      {typeof val === 'number' ? val.toFixed(2) : '0.00'}
                    </td>
                  )
                })}
              </tr>
            ))}
            <tr className="bg-slate-50 border-t-2 border-slate-200">
              <td className="p-4 text-slate-900 font-black uppercase tracking-wider">{t.rankings.colTotal}</td>
              {unis.map((u, i) => (
                <td key={u.id} className="p-4 font-mono font-black text-lg" style={{ color: COLORS[i % COLORS.length] }}>
                  {u.totalPrecise.toFixed(2)}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>

    </div>
  );
}



export default function App() {
  const urlParams = new URLSearchParams(window.location.search);
  const isPdfMode = urlParams.get('pdf_mode') === '1';
  const isAnalyticsPdf = urlParams.get('pdf_mode') === 'analytics';
  const isComparePdf = urlParams.get('pdf_mode') === 'compare';
  const initialUni = urlParams.get('uni') || '';
  // Taqqoslash tanlovi URL orqali: ?ids=ROR1,ROR2 (havolani ulashish va PDF uchun)
  const initialIds = (urlParams.get('ids') || '')
    .split(',').map((s) => s.trim()).filter(Boolean)
    .filter((id) => UNIVERSITIES.some((u) => u.id === id))
    .slice(0, 6);

  const urlLang = (urlParams.get('lang') || '').toUpperCase();
  const initialLang: Lang = urlLang === "EN" || urlLang === "RU" ? (urlLang as Lang) : "UZ";

  const PAGES: Page[] = ["home", "rankings", "universities", "university", "analytics", "methodology", "opendata", "about", "contact", "signin", "compare"];
  const urlPage = urlParams.get('page') as Page | null;
  const initialPage: Page = isPdfMode || initialUni ? "university" : initialIds.length >= 2 ? "compare" : (urlPage && PAGES.includes(urlPage) ? urlPage : "home");
  const storedLang = (() => { try { return localStorage.getItem('caitrank.lang') || ''; } catch { return ''; } })();
  const startLang: Lang = urlLang === "EN" || urlLang === "RU" || urlLang === "UZ" ? (urlLang as Lang)
    : storedLang === "EN" || storedLang === "RU" || storedLang === "UZ" ? (storedLang as Lang) : initialLang;

  const [page, setPage] = useState<Page>(initialPage);
  const [selectedUniSlug, setSelectedUniSlug] = useState<string>(initialUni);
  const [lang, setLangState] = useState<Lang>(startLang);
  const [notice, setNotice] = useState<string>("");

  const setLang = (l: Lang) => {
    setLangState(l);
    try { localStorage.setItem('caitrank.lang', l); } catch { /* saqlab bo'lmasa — faqat shu sessiya */ }
  };

  React.useEffect(() => {
    document.documentElement.lang = lang === "EN" ? "en" : lang === "RU" ? "ru" : "uz";
  }, [lang]);

  // Brauzer "Orqaga/Oldinga" tugmalari: URL -> holat
  React.useEffect(() => {
    if (isPdfMode || isAnalyticsPdf) return;
    const onPop = () => {
      const q = new URLSearchParams(window.location.search);
      const uni = q.get('uni') || '';
      const pg = q.get('page') as Page | null;
      setSelectedUniSlug(uni);
      setPage(uni ? "university" : (pg && PAGES.includes(pg) ? pg : "home"));
    };
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  React.useEffect(() => {
    if (!notice) return;
    const id = window.setTimeout(() => setNotice(""), 3500);
    return () => window.clearTimeout(id);
  }, [notice]);
  const [pinned, setPinned] = useState<string[]>(initialIds);
  const [searchQuery, setSearchQuery] = useState<string>("");

  const t = TRANSLATIONS[lang] || TRANSLATIONS.UZ;

  if (isAnalyticsPdf) return <AnalyticsReportPdf lang={lang} />;

  if (isComparePdf) {
    const list = initialIds.map((id) => UNIVERSITIES.find((u) => u.id === id)).filter(Boolean) as University[];
    if (list.length < 2) return <div style={{ padding: 24, fontFamily: 'system-ui' }}>Compare report needs at least 2 valid ROR ids in ?ids=</div>;
    return <CompareReportPdf unis={list} lang={lang} />;
  }

  if (isPdfMode) {
    const uni = UNIVERSITIES.find((u) => u.id === selectedUniSlug || u.slug === selectedUniSlug);
    if (!uni) return <div>University not found</div>;
    
    return <ReportPdf uni={uni} lang={lang} />;
  }

  const go = (p: Page, uniSlug?: string) => {
    setPage(p);
    if (uniSlug) {
      setSelectedUniSlug(uniSlug);
    }
    // Holat -> URL (sahifaga to'g'ridan-to'g'ri havola va "Orqaga" tugmasi uchun)
    const slug = uniSlug || selectedUniSlug;
    const uniId = p === "university" ? (UNIVERSITIES.find(u => u.slug === slug || u.id === slug)?.id || slug) : "";
    const qs = p === "university" && uniId ? `?uni=${uniId}`
      : p === "compare" && pinned.length >= 2 ? `?page=compare&ids=${pinned.join(",")}`
      : p === "home" ? "" : `?page=${p}`;
    const target = `${window.location.pathname}${qs}`;
    if (target !== `${window.location.pathname}${window.location.search}`) {
      window.history.pushState(null, "", target);
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const togglePin = (id: string) => {
    setPinned((prev) => {
      if (prev.includes(id)) {
        return prev.filter((x) => x !== id);
      }
      if (prev.length >= 6) {
        setNotice(lang === "UZ" ? "Taqqoslash uchun eng ko'pi bilan 6 ta universitet tanlashingiz mumkin." : lang === "RU" ? "Для сравнения можно выбрать не более 6 университетов." : "You can select up to 6 universities for comparison.");
        return prev;
      }
      return [...prev, id];
    });
  };
  
  const clearPins = () => {
    setPinned([]);
  };

  const ctxValue = {
    page,
    go,
    selectedUniSlug,
    lang,
    setLang,
    t,
    pinned,
    togglePin,
    clearPins,
    searchQuery,
    setSearchQuery,
  };

  return (
    <AppCtx.Provider value={ctxValue}>
      <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A] flex flex-col font-sans selection:bg-[#2563EB] selection:text-white">
        <Navbar />
        <main className="flex-1">
          {page === "home" && <LandingPage />}
          {page === "rankings" && <RankingsPage />}
          {page === "universities" && <UniversitiesPage />}
          {page === "university" && <UniversityProfilePage />}
          {page === "analytics" && <AnalyticsPage />}
          {page === "compare" && <ComparePage />}
          {page === "methodology" && <MethodologyPage />}
          {page === "opendata" && <OpenDataPage />}
          {page === "about" && <AboutPage />}
          {page === "contact" && <ContactPage />}
          {page === "signin" && <SignInPage />}
        </main>
        <Footer />
        {notice && (
          <div role="status" className="fixed bottom-6 left-1/2 -translate-x-1/2 z-[60] px-4 py-2.5 rounded-xl bg-[#0F172A] text-white text-sm font-semibold shadow-xl">
            {notice}
          </div>
        )}
      </div>
    </AppCtx.Provider>
  );
}
