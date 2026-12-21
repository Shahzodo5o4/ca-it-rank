// Universitet profili: talabalar, professor-o'qituvchilar va IT bakalavr dasturlari soni.
// Ball hisobiga kirmaydi; har bir qiymat manba havolasi va yili bilan ko'rsatiladi.
// Topilmagan qiymat bo'sh katak emas — "kabinet orqali kiritiladi" deb aniq yoziladi.
import React from "react";
import { Users, GraduationCap, Code2, ExternalLink, Info } from "lucide-react";
import { uniFact, fmtFact, sourceLabel, type FactField } from "../data/facts";

type Lang = "UZ" | "EN" | "RU";

export function UniFacts({ uniId, lang }: { uniId: string; lang: Lang }) {
  const L = (uz: string, en: string, ru: string) => (lang === "EN" ? en : lang === "RU" ? ru : uz);
  const items: { field: FactField; icon: React.ReactNode; label: string }[] = [
    { field: "students", icon: <Users size={16} />, label: L("Talabalar", "Students", "Студенты") },
    { field: "academic_staff", icon: <GraduationCap size={16} />, label: L("Professor-o'qituvchilar", "Academic staff", "ППС") },
    { field: "it_programs", icon: <Code2 size={16} />, label: L("IT bakalavr dasturlari", "IT bachelor programmes", "IT-программы бакалавриата") },
  ];

  return (
    <div className="mt-6 pt-6 border-t border-slate-100">
      <div className="flex flex-wrap items-baseline justify-between gap-2 mb-3">
        <p className="text-[11px] font-bold text-slate-400 uppercase tracking-widest">
          {L("Umumiy ma'lumot", "General information", "Общие сведения")}
        </p>
        <p className="text-[11px] text-slate-400 flex items-center gap-1">
          <Info size={12} />
          {L("Ball hisobiga kirmaydi · har bir qiymat manbasi bilan",
             "Not used in scoring · every value is sourced",
             "Не входит в расчёт баллов · каждое значение с источником")}
        </p>
      </div>
      <div className="grid sm:grid-cols-3 gap-3">
        {items.map(({ field, icon, label }) => {
          const f = uniFact(uniId, field);
          return (
            <div key={field} className={`p-4 rounded-2xl border ${f ? "bg-[#F8FAFC] border-slate-100" : "bg-white border-dashed border-slate-200"}`}>
              <p className="text-[11px] font-bold text-slate-500 flex items-center gap-1.5 mb-1.5">
                <span className="text-slate-400">{icon}</span>
                {label}
              </p>
              {f ? (
                <>
                  <p className="text-2xl font-black text-[#0F172A] leading-none">{fmtFact(f)}</p>
                  <a href={f.sourceUrl} target="_blank" rel="noopener noreferrer"
                     className="inline-flex items-center gap-1 mt-2 text-[11px] text-blue-600 hover:underline">
                    <ExternalLink size={11} />
                    {f.year ? `${f.year} · ` : `${L("sana ko'rsatilmagan", "undated", "без даты")} · `}
                    {sourceLabel(f.sourceType, lang)}
                  </a>
                </>
              ) : (
                <>
                  <p className="text-sm font-semibold text-slate-400 leading-snug">
                    {L("Ochiq manbada topilmadi", "Not found in open sources", "Не найдено в открытых источниках")}
                  </p>
                  <p className="text-[11px] text-slate-400 mt-1.5">
                    {L("Universitet kabineti orqali hujjat bilan kiritiladi",
                       "To be submitted with evidence via the university cabinet",
                       "Вносится с подтверждением через кабинет университета")}
                  </p>
                </>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
