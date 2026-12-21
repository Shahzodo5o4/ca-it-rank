// Universitet profili uchun joylashuv xaritasi (Leaflet + OpenStreetMap/CARTO plitkalari).
// Faqat mavjud koordinatalar ko'rsatiladi; aniq ko'cha manzili ma'lumotlarda yo'q — to'qib chiqarilmaydi.
import React from "react";
import { MapContainer, TileLayer, CircleMarker, Tooltip as LTooltip } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { MapPin, ExternalLink, Navigation } from "lucide-react";
import { UNIVERSITIES } from "../data/rankdata";
import { uniLocation } from "../data/addresses";

type Lang = "UZ" | "EN" | "RU";

const COUNTRY_NAMES: Record<string, Record<Lang, string>> = {
  KZ: { UZ: "Qozog'iston", EN: "Kazakhstan", RU: "Казахстан" },
  UZ: { UZ: "O'zbekiston", EN: "Uzbekistan", RU: "Узбекистан" },
  KG: { UZ: "Qirg'iziston", EN: "Kyrgyzstan", RU: "Кыргызстан" },
  TJ: { UZ: "Tojikiston", EN: "Tajikistan", RU: "Таджикистан" },
  TM: { UZ: "Turkmaniston", EN: "Turkmenistan", RU: "Туркменистан" },
};

// Qisqartmani uzun nom bilan birga ko'rsatish uchun yordamchi (nom juda uzun bo'lsa qisqartiriladi)
const clip = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).trimEnd() + "\u2026" : s);

export function UniMap({ name, shortName, city, countryCode, lang, uniId, onOpen }: {
  name: string; shortName: string; city?: string; countryCode: string; lang: Lang; uniId: string;
  onOpen?: (slug: string) => void;
}) {
  const loc = uniLocation(uniId);
  const lat = loc.lat ?? undefined;
  const lng = loc.lng ?? undefined;
  const address = lang === "EN" ? (loc.addressEn || loc.addressLocal) : (loc.addressLocal || loc.addressEn);
  const L = (uz: string, en: string, ru: string) => (lang === "EN" ? en : lang === "RU" ? ru : uz);
  const has = typeof lat === "number" && typeof lng === "number";
  const fmt = (v: number, pos: string, neg: string) => `${Math.abs(v).toFixed(4)}° ${v >= 0 ? pos : neg}`;
  // Shu shahardagi boshqa reyting ishtirokchilari (kontekst uchun)
  const peers = has
    ? UNIVERSITIES.filter((u) => u.id !== uniId && u.city && city && u.city === city)
        .map((u) => ({ u, l: uniLocation(u.id) }))
    : [];
  const approx = has && loc.approx;
  const peerMarkers = peers.filter((p) => p.l.lat !== null && p.l.lng !== null && !p.l.approx);

  return (
    <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-8">
      <h3 className="text-lg font-extrabold text-[#0F172A] mb-1 flex items-center gap-2">
        <MapPin size={18} className="text-[#DC2626]" />
        {L("Joylashuv", "Location", "Расположение")}
      </h3>
      <p className="text-[11px] font-bold text-slate-400 uppercase tracking-widest mb-4">
        {L("Universitet joylashgan shahar va koordinatalar", "City and coordinates of the university", "Город и координаты университета")}
      </p>
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 h-80 lg:h-auto lg:min-h-[320px] rounded-2xl overflow-hidden border border-slate-200 relative z-0 bg-slate-50">
          {has ? (
            <MapContainer center={[lat as number, lng as number]} zoom={approx ? 12 : 15} scrollWheelZoom={false} style={{ height: "100%", width: "100%" }}>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                maxZoom={19}
              />
              {peerMarkers.map(({ u, l }) => (
                <CircleMarker key={u.id} center={[l.lat as number, l.lng as number]} radius={6}
                  pathOptions={{ color: "#fff", weight: 2, fillColor: "#94A3B8", fillOpacity: 0.9 }}>
                  <LTooltip direction="top" offset={[0, -6]}>
                    <span style={{ fontWeight: 800 }}>{u.short}</span>
                    <span style={{ color: "#64748B" }}> · #{u.rank}</span>
                    <br />
                    <span style={{ fontSize: 10, color: "#334155" }}>{clip(u.name, 42)}</span>
                  </LTooltip>
                </CircleMarker>
              ))}
              <CircleMarker center={[lat as number, lng as number]} radius={18}
                pathOptions={{ color: "#2563EB", weight: 0, fillColor: "#2563EB", fillOpacity: 0.15 }} />
              <CircleMarker center={[lat as number, lng as number]} radius={9}
                pathOptions={{ color: "#fff", weight: 3, fillColor: "#2563EB", fillOpacity: 1 }}>
                <LTooltip direction="top" offset={[0, -10]} permanent>
                  <span style={{ fontWeight: 800, color: "#1D4ED8" }}>{shortName}</span>
                  <br />
                  <span style={{ fontSize: 10, fontWeight: 600, color: "#334155" }}>{clip(name, 38)}</span>
                </LTooltip>
              </CircleMarker>
            </MapContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-sm text-slate-400">
              {L("Koordinatalar kiritilmagan", "Coordinates not provided", "Координаты не указаны")}
            </div>
          )}
        </div>

        <div className="flex flex-col gap-3">
          <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-1">{L("Universitet", "University", "Университет")}</p>
            <p className="text-sm font-bold text-[#0F172A] leading-snug">{name}</p>
          </div>
          <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-1">{L("Shahar, mamlakat", "City, country", "Город, страна")}</p>
            <p className="text-sm font-bold text-[#0F172A]">{city || L("Kiritilmagan", "Not provided", "Не указан")}, {COUNTRY_NAMES[countryCode]?.[lang] || countryCode}</p>
          </div>
          <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-slate-100">
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-1">{L("Koordinatalar", "Coordinates", "Координаты")}</p>
            <p className="text-sm font-bold text-[#0F172A] font-mono">{has ? `${fmt(lat as number, "N", "S")}, ${fmt(lng as number, "E", "W")}` : "—"}</p>
            {approx && (
              <p className="text-[11px] text-amber-700 mt-1">{L("Taxminiy koordinata (bino aniq belgilanmagan)", "Approximate coordinates (building not pinned)", "Приблизительные координаты (здание не отмечено)")}</p>
            )}
          </div>
          {address ? (
            <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-slate-100">
              <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-1">{L("Manzil", "Address", "Адрес")}</p>
              <p className="text-sm font-semibold text-[#0F172A] leading-snug">{address}</p>
              {loc.sourceUrl && (
                <a href={loc.sourceUrl} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 mt-1.5 text-[11px] text-blue-600 hover:underline">
                  <ExternalLink size={11} />
                  {loc.sourceType === "official" ? L("Manba: rasmiy sayt", "Source: official website", "Источник: официальный сайт") : L("Manba: ochiq katalog", "Source: public directory", "Источник: открытый справочник")}
                  {loc.checked ? ` · ${loc.checked}` : ""}
                </a>
              )}
            </div>
          ) : (
            <div className="p-4 rounded-2xl bg-amber-50 border border-amber-100">
              <p className="text-[10px] font-bold text-amber-700 uppercase tracking-widest mb-1">{L("Aniq manzil", "Street address", "Точный адрес")}</p>
              <p className="text-xs text-amber-800">{L("Hali kiritilmagan.", "Not yet provided.", "Пока не указан.")}</p>
            </div>
          )}
          {peers.length > 0 && (
            <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-slate-100">
              <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">{L("Shu shahardagi boshqa ishtirokchilar", "Other participants in this city", "Другие участники в этом городе")} ({peers.length})</p>
              <ul className="flex flex-col divide-y divide-slate-100">
                {peers.map((p) => p.u).sort((a, b) => a.rank - b.rank).slice(0, 6).map((u) => (
                  <li key={u.id}>
                    <button
                      type="button"
                      onClick={() => onOpen?.(u.slug || u.id)}
                      disabled={!onOpen}
                      title={u.name}
                      className="w-full text-left py-1.5 group disabled:cursor-default"
                    >
                      <span className="flex items-baseline gap-2">
                        <span className="text-[11px] font-black text-[#2563EB] font-mono shrink-0">{u.short}</span>
                        <span className="text-[11px] text-slate-400 font-mono shrink-0">#{u.rank}</span>
                      </span>
                      <span className="block text-xs text-slate-700 leading-snug group-hover:text-[#2563EB] group-disabled:group-hover:text-slate-700">{u.name}</span>
                    </button>
                  </li>
                ))}
              </ul>
              {peers.length > 6 && (
                <p className="text-[11px] text-slate-400 mt-1.5">{L(`va yana ${peers.length - 6} ta`, `and ${peers.length - 6} more`, `и ещё ${peers.length - 6}`)}</p>
              )}
            </div>
          )}
          {has && (
            <div className="flex flex-wrap gap-2">
              <a href={`https://www.openstreetmap.org/?mlat=${lat}&mlon=${lng}#map=15/${lat}/${lng}`} target="_blank" rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-slate-200 text-xs font-bold text-slate-700 hover:bg-slate-50">
                <ExternalLink size={13} /> OpenStreetMap
              </a>
              <a href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(approx && address ? address : `${lat},${lng}`)}`} target="_blank" rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-slate-200 text-xs font-bold text-slate-700 hover:bg-slate-50">
                <Navigation size={13} /> Google Maps
              </a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
