// "Biz haqimizda" sahifasi. Matnlar shu faylda (3 til). Nizom bandlariga havola
// qilinmaydi — yakuniy nizom tasdiqlangach qo'shiladi.
import React from "react";
import {
  Building, ShieldCheck, Target, Scale, Lightbulb, Database, Rocket, Flag, GraduationCap,
  LineChart as LucideLineChart, Briefcase, ChevronDown, Users, CheckCircle2, Clock,
} from "lucide-react";

type Lang = "UZ" | "EN" | "RU";
type Go = (p: any) => void;

const T = {
  UZ: {
    tag: "Loyiha", title: "CA-IT Rank haqida",
    sub: "Markaziy Osiyo IT universitetlarini ochiq manbalar asosida, bir xil va tekshiriladigan qoidalar bilan baholovchi indeks.",
    missionTitle: "Maqsadimiz",
    mission: "Mintaqa universitetlarida xalqaro identifikatorlar (ROR, ORCID, DOI) va ochiq fan madaniyatini rivojlantirish, IT ta'limi va ilm-fanini har kim tekshira oladigan ochiq ma'lumotlar asosida solishtirish.",
    operatorTitle: "Reyting operatori",
    operatorName: "Muhammad al-Xorazmiy nomidagi Toshkent axborot texnologiyalari universiteti (TATU)",
    operatorDept: "Milliy va xalqaro reytinglar bo'limi", short: "TATU",
    operatorDesc: "Loyihani TATU'ning Milliy va xalqaro reytinglar bo'limi ishlab chiqadi va yuritadi. Manfaatlar to'qnashuviga yo'l qo'ymaslik uchun TATU ochiq reytingda qatnashmaydi.",
    coiTitle: "Xolislik qanday ta'minlanadi",
    coi: [
      "Operator — TATU — ochiq reyting jadvalida qatnashmaydi va boshqa OTMlar bilan solishtirilmaydi.",
      "Reytingdagi hamma OTM bir xil avtomatik qoidalar bilan baholanadi — alohida istisno yo'q.",
      "Ballar faqat ochiq manbalardagi o'lchanadigan ma'lumotlardan hisoblanadi, so'rovnoma yoki ekspert bahosi ishlatilmaydi.",
      "Qo'lda kiritilgan har bir tuzatish manbasi bilan ochiq ro'yxatda qayd etiladi.",
      "Xom qiymatlar va nashrlar ro'yxati ochiq — har kim natijani qayta hisoblab tekshira oladi.",
    ],
    teamTitle: "Jamoa",
    team: [
      ["Hamzayev Jamshid", "Bo'lim boshlig'i"],
      ["Malikov Samandar", "Menejer"],
      ["Yusufjonov Diyorbek", "Menejer"],
      ["Bahronov Shahzodjon", "Menejer, loyiha ishlab chiquvchisi"],
    ],
    whyTitle: "Yondashuv",
    why: [
      ["Ochiq va tekshiriladigan", "Ma'lumotlar, formulalar va har bir OTMga bog'langan nashrlar ro'yxati ochiq."],
      ["Xalqaro identifikatorlar", "ROR, ORCID, DOI va OpenAlex asosida — tashkilot va nashrlar aniq bog'lanadi."],
      ["O'lchanadigan ko'rsatkichlar", "Reputatsion so'rovlar yo'q: faqat ochiq manbalarda o'lchanadigan 13 ta indikator."],
    ],
    timelineTitle: "Loyiha bosqichlari (2026)",
    done: "Bajarildi", now: "Jarayonda", plan: "Reja",
    steps: [
      ["I chorak", "Konsepsiya va metodologiya", "Indikatorlar, ustunlar va hisoblash usulining dastlabki loyihasi tayyorlandi."],
      ["II chorak", "Ma'lumot yig'ish tizimi", "OpenAlex, ROR va veb-skaner orqali ma'lumot yig'ish va hisoblash dasturi ishlab chiqildi."],
      ["III chorak", "Nol tsikl (texnik sinov)", "115 ta OTM bo'yicha sinov natijalari, sayt, PDF hisobotlar va ochiq ma'lumotlar e'lon qilindi."],
      ["IV chorak", "Rasmiy ishga tushirish", "Yakuniy nizom, universitet kabineti va murojaat (apellyatsiya) tartibi; tizimni to'liq ishga tushirish."],
    ],
    audienceTitle: "Kimlar uchun",
    audience: [
      ["Abituriyentlar va ota-onalar", "IT yo'nalishidagi universitetlarni ochiq ko'rsatkichlar bo'yicha solishtirish."],
      ["Universitet rahbariyati", "Kuchli va zaif tomonlarni ko'rish, ma'lumotlar sifatini yaxshilash."],
      ["Tadqiqotchilar va tahlilchilar", "Mintaqa ilmiy salohiyatini o'rganish uchun ochiq ma'lumotlar."],
    ],
    faqTitle: "Ko'p so'raladigan savollar",
    faq: [
      ["Nol tsikl nima?", "Tizimni sinash uchun o'tkazilgan birinchi, texnik tsikl. Natijalar ochiq, lekin rasmiy reyting yakuniy nizom tasdiqlangandan keyin e'lon qilinadi."],
      ["Universitetim nega asosiy jadvalda yo'q?", "Asosiy jadvalga ROR'da ta'lim muassasasi sifatida qayd etilgan, faol rasmiy saytga ega va 2021–2025 yillarda yetarli IT nashr hamda faol IT mualliflarga ega OTMlar kiradi. Bu shartlarni hali to'liq bajarmaganlar rivojlanayotgan ishtirokchi sifatida kuzatiladi. Aniq chegaralar Metodologiya sahifasida."],
      ["TATU nega reytingda yo'q?", "TATU — reyting operatori. Manfaatlar to'qnashuviga yo'l qo'ymaslik uchun u ochiq reyting jadvalida qatnashmaydi."],
      ["Ma'lumotlar qanday yangilanadi?", "Reyting yiliga bir marta to'liq qayta hisoblanadi. Aniqlangan xatolar tuzatilsa, bu ochiq qayd etiladi."],
      ["Natijaga e'tirozimiz bor. Nima qilamiz?", "Murojaat universitet kabineti orqali qabul qilinadi — bu imkoniyat tayyorlanmoqda. Hozircha Aloqa sahifasi orqali yozishingiz mumkin; dalil sifatida OpenAlex yoki ROR havolasini ilova qiling."],
      ["Ma'lumotlarni qayerdan yuklab olsam bo'ladi?", "Ochiq ma'lumotlar sahifasida: ballar, xom qiymatlar, nashrlar ro'yxati va manzillar (CC BY 4.0)."],
    ],
    openData: "Ochiq ma'lumotlar", contact: "Aloqa", methodology: "Metodologiya",
  },
  EN: {
    tag: "Project", title: "About CA-IT Rank",
    sub: "An index that assesses Central Asian IT universities from open sources, with the same verifiable rules for everyone.",
    missionTitle: "Our aim",
    mission: "To promote international identifiers (ROR, ORCID, DOI) and open-science practice in the region's universities, and to compare IT education and research on open data that anyone can check.",
    operatorTitle: "Operator",
    operatorName: "Muhammad al-Khwarizmi Tashkent University of Information Technologies (TUIT)",
    operatorDept: "National and International Rankings Department", short: "TUIT",
    operatorDesc: "The project is developed and run by TUIT's National and International Rankings Department. To avoid a conflict of interest, TUIT does not take part in the public ranking.",
    coiTitle: "How impartiality is kept",
    coi: [
      "The operator, TUIT, does not appear in the public ranking and is not compared with other universities.",
      "Every ranked university is scored by the same automatic rules — there are no exceptions.",
      "Scores are computed only from measurable open-source data; no surveys or expert opinion are used.",
      "Every manual correction is recorded with its source in a public list.",
      "Raw inputs and publication lists are open, so anyone can recompute and check the results.",
    ],
    teamTitle: "Team",
    team: [
      ["Jamshid Hamzayev", "Head of Department"],
      ["Samandar Malikov", "Manager"],
      ["Diyorbek Yusufjonov", "Manager"],
      ["Shahzodjon Bahronov", "Manager, project developer"],
    ],
    whyTitle: "Approach",
    why: [
      ["Open and verifiable", "Data, formulas and the list of publications linked to each university are public."],
      ["International identifiers", "Built on ROR, ORCID, DOI and OpenAlex, so organisations and works are linked precisely."],
      ["Measurable indicators", "No reputation surveys: only 13 indicators measured from open sources."],
    ],
    timelineTitle: "Project stages (2026)",
    done: "Done", now: "In progress", plan: "Planned",
    steps: [
      ["Q1", "Concept and methodology", "First draft of the indicators, pillars and scoring method."],
      ["Q2", "Data collection system", "Collection and scoring software built on OpenAlex, ROR and a web scanner."],
      ["Q3", "Zero cycle (technical trial)", "Trial results for 115 universities, the website, PDF reports and open data published."],
      ["Q4", "Official launch", "Final regulations, university cabinet and appeals procedure; full launch of the system."],
    ],
    audienceTitle: "Who it is for",
    audience: [
      ["Applicants and parents", "Compare IT universities on open indicators."],
      ["University leadership", "See strengths and gaps, and improve data quality."],
      ["Researchers and analysts", "Open data for studying the region's research capacity."],
    ],
    faqTitle: "Frequently asked questions",
    faq: [
      ["What is the zero cycle?", "The first, technical cycle run to test the system. Results are public, but the official ranking will be published once the final regulations are approved."],
      ["Why is my university not in the main table?", "The main table includes universities registered in ROR as education institutions, with an active official website and enough IT publications and active IT authors in 2021–2025. Those not yet meeting all conditions are tracked as developing participants. Exact thresholds are on the Methodology page."],
      ["Why is TUIT not in the ranking?", "TUIT is the ranking operator. To avoid a conflict of interest, it does not take part in the public ranking."],
      ["How is the data updated?", "The ranking is fully recomputed once a year. Any corrected error is recorded publicly."],
      ["We disagree with a result. What can we do?", "Requests will be handled through the university cabinet, which is being prepared. Until then, write via the Contact page and attach an OpenAlex or ROR link as evidence."],
      ["Where can I download the data?", "On the Open data page: scores, raw inputs, publication lists and addresses (CC BY 4.0)."],
    ],
    openData: "Open data", contact: "Contact", methodology: "Methodology",
  },
  RU: {
    tag: "Проект", title: "О CA-IT Rank",
    sub: "Индекс, оценивающий IT-университеты Центральной Азии по открытым источникам и единым проверяемым правилам.",
    missionTitle: "Наша цель",
    mission: "Развивать в вузах региона международные идентификаторы (ROR, ORCID, DOI) и культуру открытой науки, сравнивать IT-образование и исследования на открытых данных, которые может проверить каждый.",
    operatorTitle: "Оператор",
    operatorName: "Ташкентский университет информационных технологий имени Мухаммада аль-Хорезми (ТУИТ)",
    operatorDept: "Отдел национальных и международных рейтингов", short: "ТУИТ",
    operatorDesc: "Проект разрабатывает и ведёт отдел национальных и международных рейтингов ТУИТ. Во избежание конфликта интересов ТУИТ не участвует в открытом рейтинге.",
    coiTitle: "Как обеспечивается беспристрастность",
    coi: [
      "Оператор — ТУИТ — не участвует в открытом рейтинге и не сравнивается с другими вузами.",
      "Все вузы рейтинга оцениваются по одним и тем же автоматическим правилам — исключений нет.",
      "Баллы рассчитываются только по измеримым данным из открытых источников; опросы и экспертные оценки не используются.",
      "Каждая ручная правка фиксируется с источником в открытом списке.",
      "Исходные значения и списки публикаций открыты — любой может пересчитать и проверить результат.",
    ],
    teamTitle: "Команда",
    team: [
      ["Хамзаев Жамшид", "Начальник отдела"],
      ["Маликов Самандар", "Менеджер"],
      ["Юсуфжонов Диёрбек", "Менеджер"],
      ["Бахронов Шахзоджон", "Менеджер, разработчик проекта"],
    ],
    whyTitle: "Подход",
    why: [
      ["Открыто и проверяемо", "Данные, формулы и список публикаций каждого вуза находятся в открытом доступе."],
      ["Международные идентификаторы", "На основе ROR, ORCID, DOI и OpenAlex — организации и публикации связаны точно."],
      ["Измеримые показатели", "Без репутационных опросов: только 13 индикаторов из открытых источников."],
    ],
    timelineTitle: "Этапы проекта (2026)",
    done: "Выполнено", now: "В процессе", plan: "План",
    steps: [
      ["I квартал", "Концепция и методология", "Подготовлен первый проект индикаторов, столпов и метода расчёта."],
      ["II квартал", "Система сбора данных", "Разработана программа сбора и расчёта на основе OpenAlex, ROR и веб-сканера."],
      ["III квартал", "Нулевой цикл (технический тест)", "Опубликованы тестовые результаты по 115 вузам, сайт, PDF-отчёты и открытые данные."],
      ["IV квартал", "Официальный запуск", "Итоговое положение, кабинет вуза и порядок апелляций; полный запуск системы."],
    ],
    audienceTitle: "Для кого",
    audience: [
      ["Абитуриенты и родители", "Сравнение IT-вузов по открытым показателям."],
      ["Руководство вузов", "Сильные и слабые стороны, улучшение качества данных."],
      ["Исследователи и аналитики", "Открытые данные для изучения научного потенциала региона."],
    ],
    faqTitle: "Часто задаваемые вопросы",
    faq: [
      ["Что такое нулевой цикл?", "Первый, технический цикл для проверки системы. Результаты открыты, а официальный рейтинг будет опубликован после утверждения итогового положения."],
      ["Почему моего вуза нет в основной таблице?", "В основную таблицу входят вузы, зарегистрированные в ROR как образовательные организации, с действующим официальным сайтом и достаточным числом IT-публикаций и активных IT-авторов в 2021–2025 гг. Остальные учитываются как развивающиеся участники. Точные пороги — на странице методологии."],
      ["Почему ТУИТ нет в рейтинге?", "ТУИТ — оператор рейтинга. Во избежание конфликта интересов он не участвует в открытом рейтинге."],
      ["Как обновляются данные?", "Рейтинг полностью пересчитывается раз в год. Исправленные ошибки фиксируются открыто."],
      ["Мы не согласны с результатом. Что делать?", "Обращения будут приниматься через кабинет вуза — эта возможность готовится. Пока можно написать через страницу «Контакты», приложив ссылку на OpenAlex или ROR."],
      ["Где скачать данные?", "На странице «Открытые данные»: баллы, исходные значения, списки публикаций и адреса (CC BY 4.0)."],
    ],
    openData: "Открытые данные", contact: "Контакты", methodology: "Методология",
  },
};

const initials = (name: string) => name.split(/\s+/).slice(0, 2).map((p) => p[0]).join("").toUpperCase();
const AVATAR = ["#1E3A8A", "#0D9488", "#7C3AED", "#D97706"];

export default function AboutView({ lang, go }: { lang: Lang; go: Go }) {
  const L = T[lang] || T.UZ;
  const stepIcons = [Lightbulb, Database, Rocket, Flag];
  const stepState = ["done", "done", "now", "plan"] as const;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-12">
      <div className="mb-8 pb-6 border-b border-[rgba(15,23,42,0.07)]">
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-bold tracking-wider uppercase bg-[#EFF6FF] text-[#2563EB] border border-[#DBEAFE] mb-3">{L.tag}</span>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#0F172A]">{L.title}</h1>
        <p className="text-sm text-[#64748B] mt-1.5 max-w-3xl leading-relaxed">{L.sub}</p>
      </div>

      {/* Maqsad */}
      <section className="mb-14">
        <h2 className="text-2xl font-black text-[#0F172A] mb-6">{L.missionTitle}</h2>
        <div className="p-8 rounded-3xl bg-blue-50 border border-blue-100">
          <p className="text-lg text-blue-900 leading-relaxed font-medium">{L.mission}</p>
        </div>
      </section>

      {/* Operator va jamoa */}
      <section className="mb-14 grid lg:grid-cols-2 gap-6">
        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
          <h2 className="text-xl font-black text-[#0F172A] mb-5">{L.operatorTitle}</h2>
          <div className="flex gap-4 items-start">
            <div className="w-16 h-16 rounded-2xl bg-white shadow-sm border border-[rgba(15,23,42,0.08)] flex items-center justify-center shrink-0">
              <Building size={30} className="text-blue-600" />
            </div>
            <div>
              <h3 className="text-base font-bold text-[#0F172A] leading-snug">{L.operatorName}</h3>
              <p className="text-sm font-semibold text-blue-700 mt-1">{L.operatorDept}</p>
              <p className="text-sm text-[#64748B] mt-2 leading-relaxed">{L.operatorDesc}</p>
            </div>
          </div>
          <div className="mt-6 p-4 rounded-2xl bg-slate-50 border border-slate-100">
            <h4 className="text-sm font-bold text-[#0F172A] mb-3 flex items-center gap-2"><Scale size={16} className="text-[#0D9488]" />{L.coiTitle}</h4>
            <ul className="space-y-2">
              {L.coi.map((c) => (
                <li key={c} className="flex gap-2 text-xs text-slate-600 leading-relaxed">
                  <CheckCircle2 size={14} className="text-emerald-600 shrink-0 mt-px" />{c}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="p-6 rounded-3xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
          <h2 className="text-xl font-black text-[#0F172A] mb-1 flex items-center gap-2"><Users size={20} className="text-blue-600" />{L.teamTitle}</h2>
          <p className="text-sm text-[#64748B] mb-5">{L.operatorDept}, {L.short}</p>
          <div className="grid sm:grid-cols-3 gap-3">
            {L.team.map(([name, role], i) => (
              <div key={name} className={`flex items-center gap-3 p-4 min-w-0 rounded-2xl border ${i === 0 ? "bg-blue-50 border-blue-100 sm:col-span-3" : "bg-slate-50 border-slate-100"}`}>
                <div className="w-11 h-11 rounded-full flex items-center justify-center text-white text-sm font-black shrink-0" style={{ background: AVATAR[i % AVATAR.length] }}>
                  {initials(name)}
                </div>
                <div className="min-w-0">
                  <p className="font-bold text-[#0F172A] text-sm">{name}</p>
                  <p className="text-xs text-[#64748B]">{role}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Yondashuv */}
      <section className="mb-14">
        <h2 className="text-2xl font-black text-[#0F172A] mb-6">{L.whyTitle}</h2>
        <div className="grid md:grid-cols-3 gap-6">
          {L.why.map(([title, desc], i) => {
            const Icon = [ShieldCheck, Target, Database][i];
            const cls = ["bg-indigo-50 text-indigo-600", "bg-teal-50 text-teal-600", "bg-rose-50 text-rose-600"][i];
            return (
              <div key={title} className="p-6 rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] shadow-xs">
                <div className={`w-12 h-12 rounded-xl flex items-center justify-center mb-4 ${cls}`}><Icon size={24} /></div>
                <h4 className="font-bold text-[#0F172A] mb-2">{title}</h4>
                <p className="text-sm text-[#64748B]">{desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Bosqichlar */}
      <section className="mb-14">
        <h2 className="text-2xl font-black text-[#0F172A] mb-6">{L.timelineTitle}</h2>
        <div className="grid md:grid-cols-4 gap-4">
          {L.steps.map(([q, title, desc], i) => {
            const Icon = stepIcons[i];
            const st = stepState[i];
            const badge = st === "done"
              ? <span className="inline-flex items-center gap-1 text-[11px] font-bold text-emerald-700"><CheckCircle2 size={12} />{L.done}</span>
              : st === "now"
                ? <span className="inline-flex items-center gap-1 text-[11px] font-bold text-blue-700"><Clock size={12} />{L.now}</span>
                : <span className="inline-flex items-center gap-1 text-[11px] font-bold text-slate-500"><Flag size={12} />{L.plan}</span>;
            return (
              <div key={q} className={`relative p-5 rounded-2xl border shadow-xs ${st === "now" ? "bg-blue-50 border-blue-200" : st === "plan" ? "bg-white border-dashed border-slate-300" : "bg-white border-slate-100"}`}>
                <div className="flex items-center justify-between mb-3">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center text-white ${st === "plan" ? "bg-slate-400" : "bg-blue-600"}`}><Icon size={16} /></div>
                  <time className="font-mono text-xs text-blue-600 font-bold">{q} 2026</time>
                </div>
                <div className="font-bold text-slate-900">{title}</div>
                <div className="text-sm text-slate-500 mt-1 leading-relaxed">{desc}</div>
                <div className="mt-3">{badge}</div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Auditoriya */}
      <section className="mb-14">
        <h2 className="text-2xl font-black text-[#0F172A] mb-6">{L.audienceTitle}</h2>
        <div className="grid md:grid-cols-3 gap-4">
          {L.audience.map(([title, desc], i) => {
            const Icon = [GraduationCap, LucideLineChart, Briefcase][i];
            const cls = ["bg-blue-100 text-blue-600", "bg-purple-100 text-purple-600", "bg-emerald-100 text-emerald-600"][i];
            return (
              <div key={title} className="flex items-start gap-3 p-4 rounded-xl bg-slate-50 border border-slate-100">
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${cls}`}><Icon size={16} /></div>
                <div>
                  <h4 className="font-bold text-[#0F172A] text-sm">{title}</h4>
                  <p className="text-xs text-[#64748B]">{desc}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* FAQ */}
      <section>
        <h2 className="text-2xl font-black text-[#0F172A] mb-6">{L.faqTitle}</h2>
        <div className="space-y-3">
          {L.faq.map(([q, a]) => (
            <details key={q} className="group p-4 rounded-2xl bg-white border border-[rgba(15,23,42,0.08)] cursor-pointer">
              <summary className="font-bold text-[#0F172A] flex justify-between items-center outline-none list-none">
                {q}
                <span className="transition group-open:rotate-180"><ChevronDown size={18} className="text-slate-400" /></span>
              </summary>
              <div className="mt-3 text-sm text-[#64748B] leading-relaxed">{a}</div>
            </details>
          ))}
        </div>
        <div className="flex flex-wrap gap-2 mt-6">
          {([["opendata", L.openData], ["methodology", L.methodology], ["contact", L.contact]] as const).map(([p, label]) => (
            <button key={p} onClick={() => go(p)} className="px-4 py-2 rounded-xl bg-[#0F172A] text-white text-xs font-bold hover:bg-[#1E293B]">{label}</button>
          ))}
        </div>
      </section>
    </div>
  );
}
