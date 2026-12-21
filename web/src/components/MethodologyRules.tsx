// Metodologiya sahifasining hisoblash qoidalari bo'limi.
// Qiymatlar config/settings.yaml bilan bir xil: Kref — 95-protsentil, faollashtirish
// shartlari (70% / 50% / 6), Monte-Karlo 1000 iteratsiya, sezgirlik ±20%.
import React from "react";
import { Calculator, ToggleRight, Activity, Link2, UserMinus, CalendarClock, FlaskConical } from "lucide-react";
import { UNIVERSITIES, META } from "../data/rankdata";

type Lang = "UZ" | "EN" | "RU";

const T = {
  UZ: {
    title: "Ball qanday hisoblanadi",
    sub: "Xom qiymatdan yakuniy balgacha bo'lgan yo'l va uni cheklaydigan qoidalar.",
    steps: [
      ["1. Xom qiymat (K)", "Har bir indikator uchun ochiq manbalardan o'lchangan qiymat: nashr soni, iqtibos, ulush yoki tekshiruv natijasi. Formulalar yuqorida keltirilgan."],
      ["2. Ballga aylantirish", "I = min(Bm × K / Kref, Bm). Bu yerda Bm — indikatorning maksimal bali, Kref — mintaqadagi yuqori daraja. Kref ga yetgan OTM to'liq ball oladi, undan yuqorisi qo'shimcha ball bermaydi."],
      ["3. Kref (yuqori daraja)", "Ligadagi barcha qiymatlarning 95-protsentili. Agar ligada 20 tadan kam OTM bo'lsa — eng yuqori 3 ta natijaning o'rtachasi. Kref har tsiklda qayta hisoblanadi va e'lon qilinadi."],
      ["4. Ustun va umumiy ball", "Indikator ballari ustunlar bo'yicha yig'iladi, ustunlar yig'indisi 100 ball beradi."],
    ],
    logNote: "1, 2 va 8-indikatorlarda ln(1 + x) ishlatiladi: bitta juda katta qiymat butun shkalani egallab ketmasligi uchun.",
    actTitle: "Indikator qachon faol bo'ladi",
    actSub: "Ishonchsiz o'lchov reytingga kirmaydi. Indikator faollashishi uchun to'rt shart birga bajarilishi kerak:",
    act: [
      "Qamrov: ligadagi OTMlarning kamida 70% ida o'lchangan qiymat bor.",
      "Farqlanish: qiymatlarning kamida 50% i bir-biridan farq qiladi.",
      "Kref indikator uchun belgilangan minimal darajadan past emas.",
      "Ligada kamida 6 ta OTM bor.",
    ],
    redTitle: "Nofaol indikator og'irligi",
    red: "Indikator nofaol bo'lsa, uning ballari o'sha ustundagi faol indikatorlarga qayta taqsimlanadi (ko'pi bilan ikki barobargacha). Hajmga bog'liq bo'lmagan (ulush) indikatorlar ustun og'irligining kamida 30% ini saqlab qoladi. Ustun ichida imkon bo'lmasa, og'irlik boshqa ustunlarga o'tadi.",
    ciTitle: "Ishonch oralig'i va o'rinlar",
    ci: [
      "Har bir OTM uchun 1000 iteratsiyali Monte-Karlo simulyatsiyasi o'tkaziladi: manbalardagi kichik xatoliklar ball qanchalik tebranishini ko'rsatadi.",
      "Natijada 95% ishonch oralig'i chiqadi — u profil sahifasida va PDF hisobotda ko'rsatiladi.",
      "Oraliqlari kesishgan OTMlar «statistik jihatdan farqlanmaydigan» deb belgilanadi: ular orasidagi o'rin farqi ma'noga ega emas.",
      "O'rinlar aniq raqam bilan beriladi; ballari teng OTMlar bir xil o'rinni egallaydi.",
    ],
    bskTitle: "Nashrning universitetga bog'lanish sifati",
    bsk: "Maqola ROR identifikatori orqali bog'langan bo'lsa — to'liq ishonch (1.0), faqat nom bo'yicha mos kelgan bo'lsa — 0.7, universitet o'zi da'vo qilgan bo'lsa — 0.4. Ko'rsatkich 0.6 dan past bo'lsa, natijaga ogohlantirish belgisi qo'yiladi. Shuning uchun affiliatsiyada ROR ID ni ko'rsatish ham alohida indikator (13) sifatida rag'batlantiriladi.",
    outTitle: "Kim jadvalga kirmaydi",
    out: [
      "Minimal shartlarni bajarmaganlar — «rivojlanayotgan ishtirokchi» sifatida kuzatiladi, ball olmaydi va Kref ga ta'sir qilmaydi.",
      "Filiallar — bosh tashkilot bilan birga o'lchanadi, alohida qatorda ball olmaydi.",
      "ROR reyestrida yo'q yoki 'education' turida bo'lmagan tashkilotlar.",
      "Harbiy va maxsus idoraviy OTMlar.",
      "Reytingdan chiqishni tanlagan OTMlar — jumladan operator (TATU), manfaatlar to'qnashuvi sababli.",
    ],
    dataTitle: "Ma'lumot davri va yangilanishi",
    data: [
      "Nashrlar va iqtiboslar: 2021–2025.",
      "Veb-infratuzilma va identifikatorlar: o'lchov sanasidagi holat.",
      "Ma'lumotlar bir tsiklda muzlatiladi; har bir qiymat manbasi va olingan sanasi bilan saqlanadi.",
      "Reyting yiliga bir marta to'liq qayta hisoblanadi; oraliqdagi tuzatishlar ochiq qayd etiladi.",
    ],
    sensTitle: "Sezgirlik tekshiruvi",
    sens: "Har bir tsiklda natija barqarorligi tekshiriladi: og'irliklar ±20% ga o'zgartiriladi, faol muallif ta'rifi 1, 2 va 3 ta nashr variantlarida qayta hisoblanadi, davr bir yilga suriladi. Ikki indikator o'rtasidagi korrelyatsiya 0.90 dan oshsa, ular bir xil narsani o'lchayotgani belgilanadi.",
    footer: (n: number, c: string) => `Joriy tsikl: ${c}. Ligada ${n} ta OTM. Barcha qiymatlar va formulalar ochiq ma'lumotlar sahifasida yuklab olinadi.`,
  },
  EN: {
    title: "How a score is calculated",
    sub: "From the raw measurement to the final score, and the rules that constrain it.",
    steps: [
      ["1. Raw value (K)", "For each indicator, a value measured from open sources: publication counts, citations, shares or verification results. The formulas are listed above."],
      ["2. Converting to points", "I = min(Bm × K / Kref, Bm), where Bm is the indicator's maximum and Kref the regional high level. Reaching Kref earns full points; going beyond it earns nothing extra."],
      ["3. Kref (the high level)", "The 95th percentile of all values in the league. With fewer than 20 universities, the mean of the top three is used instead. Kref is recomputed and published every cycle."],
      ["4. Pillar and total score", "Indicator points add up within pillars, and the pillars add up to 100."],
    ],
    logNote: "Indicators 1, 2 and 8 use ln(1 + x) so that a single very large value cannot dominate the scale.",
    actTitle: "When an indicator is active",
    actSub: "An unreliable measurement does not enter the ranking. All four conditions must hold:",
    act: [
      "Coverage: at least 70% of the league has a measured value.",
      "Discrimination: at least 50% of the values differ from one another.",
      "Kref is not below the minimum set for that indicator.",
      "The league has at least 6 universities.",
    ],
    redTitle: "Weight of an inactive indicator",
    red: "If an indicator is inactive, its points are redistributed to the active indicators of the same pillar (at most a twofold increase). Size-independent (share) indicators keep at least 30% of the pillar's weight. If the pillar cannot absorb it, the weight moves to other pillars.",
    ciTitle: "Confidence intervals and ranks",
    ci: [
      "Each university is run through a 1000-iteration Monte Carlo simulation showing how much small source errors move the score.",
      "The result is a 95% confidence interval, shown on the profile page and in the PDF report.",
      "Universities whose intervals overlap are marked “statistically indistinguishable”: the rank gap between them is not meaningful.",
      "Ranks are exact numbers; universities with equal scores share a rank.",
    ],
    bskTitle: "Quality of the publication–university link",
    bsk: "A paper linked through a ROR identifier counts in full (1.0); matched only by name, 0.7; claimed by the university itself, 0.4. Below 0.6 the result carries a warning flag. This is why carrying the ROR ID in the affiliation is itself rewarded in indicator 13.",
    outTitle: "Who is not in the table",
    out: [
      "Universities below the minimum thresholds — tracked as “developing participants”, scored nowhere and excluded from Kref.",
      "Branches — measured inside their parent university, not as a separate row.",
      "Organisations absent from ROR or not registered there as 'education'.",
      "Military and special-agency institutions.",
      "Universities that opted out — including the operator (TUIT), because of the conflict of interest.",
    ],
    dataTitle: "Data window and updates",
    data: [
      "Publications and citations: 2021–2025.",
      "Web infrastructure and identifiers: state at the time of measurement.",
      "Data are frozen for the cycle; every value is stored with its source and collection date.",
      "The ranking is fully recomputed once a year; corrections in between are recorded publicly.",
    ],
    sensTitle: "Sensitivity check",
    sens: "Every cycle tests how stable the result is: weights are perturbed by ±20%, the active-author definition is recomputed at 1, 2 and 3 works, and the period is shifted by one year. A correlation above 0.90 between two indicators flags them as measuring the same thing.",
    footer: (n: number, c: string) => `Current cycle: ${c}. ${n} universities in the league. All values and formulas can be downloaded from the open data page.`,
  },
  RU: {
    title: "Как рассчитывается балл",
    sub: "Путь от исходного измерения до итогового балла и правила, которые его ограничивают.",
    steps: [
      ["1. Исходное значение (K)", "Для каждого индикатора — значение, измеренное по открытым источникам: число публикаций, цитирования, доли или результаты проверок. Формулы приведены выше."],
      ["2. Перевод в баллы", "I = min(Bm × K / Kref, Bm), где Bm — максимум индикатора, Kref — высокий уровень по региону. Достигший Kref получает полный балл, превышение ничего не добавляет."],
      ["3. Kref (высокий уровень)", "95-й перцентиль всех значений лиги. Если вузов меньше 20 — среднее трёх лучших результатов. Kref пересчитывается и публикуется каждый цикл."],
      ["4. Балл столпа и итог", "Баллы индикаторов складываются внутри столпов, а столпы дают в сумме 100."],
    ],
    logNote: "В индикаторах 1, 2 и 8 применяется ln(1 + x), чтобы одно очень большое значение не подчинило себе всю шкалу.",
    actTitle: "Когда индикатор активен",
    actSub: "Ненадёжное измерение в рейтинг не попадает. Должны выполняться все четыре условия:",
    act: [
      "Охват: значение измерено минимум у 70% вузов лиги.",
      "Различимость: минимум 50% значений отличаются друг от друга.",
      "Kref не ниже минимума, установленного для этого индикатора.",
      "В лиге не менее 6 вузов.",
    ],
    redTitle: "Вес неактивного индикатора",
    red: "Если индикатор неактивен, его баллы перераспределяются между активными индикаторами того же столпа (не более чем двукратно). Индикаторы-доли, не зависящие от размера, сохраняют минимум 30% веса столпа. Если столп не может это вместить, вес переходит другим столпам.",
    ciTitle: "Доверительные интервалы и места",
    ci: [
      "Для каждого вуза выполняется симуляция Монте-Карло (1000 итераций): она показывает, насколько малые ошибки источников двигают балл.",
      "Результат — 95% доверительный интервал, он показан в профиле и в PDF-отчёте.",
      "Вузы с пересекающимися интервалами отмечаются как «статистически неразличимые»: разрыв в местах между ними незначим.",
      "Места даются точными номерами; вузы с равными баллами делят место.",
    ],
    bskTitle: "Качество привязки публикации к вузу",
    bsk: "Публикация, связанная через идентификатор ROR, учитывается полностью (1.0); совпавшая только по названию — 0.7; заявленная самим вузом — 0.4. Ниже 0.6 результат помечается предупреждением. Поэтому указание ROR ID в аффилиации отдельно поощряется индикатором 13.",
    outTitle: "Кого нет в таблице",
    out: [
      "Вузы ниже минимальных порогов — учитываются как «развивающиеся участники», баллов не получают и в Kref не входят.",
      "Филиалы — измеряются вместе с головной организацией, отдельной строкой баллов не получают.",
      "Организации, отсутствующие в ROR или зарегистрированные там не как 'education'.",
      "Военные и специальные ведомственные вузы.",
      "Вузы, отказавшиеся от участия, — включая оператора (ТУИТ) из-за конфликта интересов.",
    ],
    dataTitle: "Период данных и обновление",
    data: [
      "Публикации и цитирования: 2021–2025.",
      "Веб-инфраструктура и идентификаторы: состояние на момент измерения.",
      "Данные замораживаются на цикл; каждое значение хранится с источником и датой сбора.",
      "Рейтинг полностью пересчитывается раз в год; исправления между циклами фиксируются открыто.",
    ],
    sensTitle: "Проверка устойчивости",
    sens: "Каждый цикл проверяется устойчивость результата: веса меняются на ±20%, определение активного автора пересчитывается для 1, 2 и 3 публикаций, период сдвигается на год. Корреляция выше 0.90 между двумя индикаторами помечает их как измеряющие одно и то же.",
    footer: (n: number, c: string) => `Текущий цикл: ${c}. В лиге ${n} вузов. Все значения и формулы можно скачать на странице открытых данных.`,
  },
};

export default function MethodologyRules({ lang }: { lang: Lang }) {
  const L = T[lang] || T.UZ;
  const Card = ({ icon: Icon, color, title, children }: { icon: any; color: string; title: string; children: React.ReactNode }) => (
    <div className="p-6 rounded-2xl bg-[#F8FAFC] border border-slate-100">
      <h3 className="font-extrabold text-[#0F172A] mb-3 flex items-center gap-2">
        <Icon size={18} style={{ color }} />{title}
      </h3>
      {children}
    </div>
  );
  const List = ({ items }: { items: string[] }) => (
    <ul className="text-sm text-slate-600 space-y-1.5 list-disc pl-5 leading-relaxed">
      {items.map((x) => <li key={x}>{x}</li>)}
    </ul>
  );

  return (
    <div className="p-8 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs mb-8">
      <h2 className="text-xl font-extrabold text-[#0F172A] mb-1">{L.title}</h2>
      <p className="text-sm text-slate-500 mb-6">{L.sub}</p>

      <div className="grid md:grid-cols-2 gap-4 mb-4">
        {L.steps.map(([t, d]) => (
          <div key={t} className="p-5 rounded-2xl bg-white border border-slate-200">
            <h4 className="font-bold text-[#0F172A] mb-1.5">{t}</h4>
            <p className="text-sm text-slate-600 leading-relaxed">{d}</p>
          </div>
        ))}
      </div>
      <p className="text-xs text-slate-500 mb-8 flex gap-2">
        <Calculator size={14} className="shrink-0 mt-px text-slate-400" />{L.logNote}
      </p>

      <div className="grid lg:grid-cols-2 gap-4">
        <Card icon={ToggleRight} color="#0D9488" title={L.actTitle}>
          <p className="text-sm text-slate-600 mb-2">{L.actSub}</p>
          <List items={L.act} />
          <h4 className="font-bold text-[#0F172A] mt-4 mb-1 text-sm">{L.redTitle}</h4>
          <p className="text-sm text-slate-600 leading-relaxed">{L.red}</p>
        </Card>

        <Card icon={Activity} color="#2563EB" title={L.ciTitle}>
          <List items={L.ci} />
        </Card>

        <Card icon={Link2} color="#7C3AED" title={L.bskTitle}>
          <p className="text-sm text-slate-600 leading-relaxed">{L.bsk}</p>
        </Card>

        <Card icon={UserMinus} color="#DC2626" title={L.outTitle}>
          <List items={L.out} />
        </Card>

        <Card icon={CalendarClock} color="#D97706" title={L.dataTitle}>
          <List items={L.data} />
        </Card>

        <Card icon={FlaskConical} color="#0891B2" title={L.sensTitle}>
          <p className="text-sm text-slate-600 leading-relaxed">{L.sens}</p>
        </Card>
      </div>

      <p className="text-xs text-slate-400 mt-6">{L.footer(UNIVERSITIES.length, META.cycleId)}</p>
    </div>
  );
}
