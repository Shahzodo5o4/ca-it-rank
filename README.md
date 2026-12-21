# CA-IT Rank — Markaziy Osiyo IT universitetlari reytingi

Markaziy Osiyo mamlakatlaridagi universitetlarning axborot texnologiyalari
sohasidagi ilmiy, innovatsion va raqamli faoliyatini **faqat ochiq manbalar**
asosida baholaydigan indeks: hisoblash yadrosi, veb-platforma va ochiq
ma'lumotlar to'plami.

Reyting operatori: Muhammad al-Xorazmiy nomidagi Toshkent axborot
texnologiyalari universitetining Milliy va xalqaro reytinglar bo'limi.

> **Nomlash qoidasi.** Natijalar «CA-IT Rank ochiq manba indeksi» sifatida
> e'lon qilinadi, «Markaziy Osiyoning eng yaxshi universitetlari» sifatida
> emas. Indeks faqat IT sohasidagi, ochiq manbalardan o'lchanadigan
> ko'rsatkichlarni baholaydi.

---

## Hozirgi holat

| | |
|---|---|
| Tsikl | Nol tsikl — texnik sinov, rasmiy reyting emas |
| Nashrlar davri | 2021–2025 |
| Ko'rib chiqilgan tashkilotlar | 293 |
| Ballangan universitetlar | 115 |
| Mamlakatlar | O'zbekiston, Qozog'iston, Qirg'iziston, Tojikiston, Turkmaniston |
| Ustunlar / indikatorlar | 5 / 13, jami 100 ball |
| Nizom | 7.0 (loyiha) — Boshqaruv kengashi tasdig'ini kutmoqda |

Reyting operatori vazifasini bajaruvchi universitet manfaatlar to'qnashuviga
yo'l qo'ymaslik uchun reyting jadvalida **qatnashmaydi** (Nizom, 11-band).

## Asosiy qoidalar

**Zero-API.** Ko'rsatkichlar universitetlardan so'ralmaydi. Faqat tashqi,
mustaqil va mashina o'qiy oladigan manbalar ishlatiladi. Ochiq manbadan
o'lchab bo'lmaydigan indikator reytingga kiritilmaydi.

**Ballash.** Har bir indikator uchun `I = min(Bm · K / Kref, Bm)`, bu yerda
`Kref` — ligadagi qiymatlarning 95-protsentili (ligada 20 tadan kam universitet
bo'lsa — eng yuqori uchtasining o'rtachasi).

**Faollashtirish.** Indikator to'rt shart bir vaqtda bajarilgandagina hisobga
kiradi: qiymat universitetlarning ≥70 % ida bor; qiymatlarning ≥50 % i
bir-biridan farq qiladi; Kref minimal darajadan past emas; ligada ≥6
universitet bor. Faollashtirilmagan indikatorning bali ustun ichida qayta
taqsimlanadi (nominal vazndan ≤2 barobar), ustun vaznining ≥30 % i hajmga
bog'liq bo'lmagan indikatorlarda qoladi.

**Aniqlik.** Har bir universitet uchun 1000 iteratsiyali Monte-Karlo
simulyatsiyasi, 95 % ishonch oralig'i va «statistik jihatdan farqlanmaydi»
belgisi. O'rinlar aniq raqam bilan beriladi, teng ball — teng o'rin.

**Takrorlanuvchanlik.** Tsikl ma'lumotlari muzlatiladi va SHA-256 nazorat
yig'indilari bilan e'lon qilinadi. Har bir qiymat manbasi, so'rovi va olingan
sanasi bilan saqlanadi.

To'liq metodologiya: [`docs/nizom_yakuniy.md`](docs/nizom_yakuniy.md).

## Ma'lumot manbalari

OpenAlex (nashr, iqtibos, muallif, hamkorlik, ochiq kirish) · ROR (tashkilot
identifikatori) · SCImago/Scopus (jurnal kvartili) · DOAJ va DBLP
(indekslanish) · Retraction Watch (qaytarib olingan maqolalar) · OpenDOAR va
ROAR (repozitoriylar) · ICPC va CTFtime (talabalar musobaqalari) · loyihaning
o'z ochiq veb-skaneri (tarmoq va veb-infratuzilma).

Universitetlarning talabalar, professor-o'qituvchilar va IT bakalavr
dasturlari soni ([`data/uni_facts.csv`](data/uni_facts.csv)) **ball hisobiga
kirmaydi** — ular rasmiy saytlar, akkreditatsiya hisobotlari va davlat
reyestrlaridan, har biri manba havolasi va yili bilan olingan.

## Loyiha tuzilishi

```
catrank/        hisoblash yadrosi: konnektorlar, formulalar, DuckDB modeli
config/         indikatorlar, vaznlar, chegaralar (YAML)
scripts/        tsiklni yuritish, ma'lumot yig'ish, eksport, hisobotlar
tests/          pytest to'plami (tarmoq talab qilmaydi)
data/           kirish ro'yxatlari va manbalar manifesti
docs/           Nizom va texnik hujjatlar
web/            React + Vite sayti, ochiq ma'lumotlar va PDF hisobotlar
```

## Ishga tushirish

**Hisoblash yadrosi**

```bash
pip install duckdb pyyaml numpy pytest xlsxwriter pandas
python -m pytest tests/ -q
python scripts/run_cycle.py --db cycle.duckdb --outdir out
```

**Sayt**

```bash
cd web
npm install
npm run dev          # http://localhost:5173
```

**PDF hisobotlar** (sayt ishlab turganda, boshqa oynada)

```bash
cd web
npx tsx scripts/generate_pdfs.ts --force
```

### Repozitoriyga kirmagan fayllar

Hajmi katta uchinchi tomon yuklamalari repozitoriyda saqlanmaydi; ularning
manzili, litsenziyasi, hajmi va SHA-256 i
[`data/registers_manifest.json`](data/registers_manifest.json) da qayd etilgan:

- `data/retraction_watch.csv` — Crossref/Retraction Watch (CC0)
- `data/scimagojr_<yil>.csv` — SCImago Journal Rank jadvallari
- `data/v2.11-*-ror-data.zip` — ROR reyestrining to'liq nusxasi (CC0)
- `cache/` — manbalardan olingan javoblarning keshi (skript qayta yuklaydi)

## Ochiq ma'lumotlar

`web/public/data/` ichida: yakuniy ballar va indikatorlar, xom kirish
qiymatlari, har bir universitetga bog'langan nashrlar ro'yxati, yillik nashr
va iqtiboslar, manzillar, ustunlar izohi. Formatlar: CSV, XLSX, JSON.
Litsenziya: **CC BY 4.0**.

`web/public/reports/` ichida har bir universitet uchun va mintaqa bo'yicha
PDF hisobotlar — o'zbek, ingliz va rus tillarida.

## Holati va cheklovlari

Nol tsikl texnik sinov hisoblanadi: uning maqsadi tizimni, manbalarni va
formulalarni amalda tekshirish. Natijalar ochiq, biroq rasmiy reyting sifatida
qaralmaydi. Nizom hali Boshqaruv kengashi tomonidan tasdiqlanmagan.
Universitet kabineti (da'vo va tasdiqlash) ishlab chiqilmoqda.

## Litsenziya

- **Kod** (`catrank/`, `scripts/`, `tests/`, `web/src/`, `web/scripts/`) — MIT,
  [`LICENSE`](LICENSE) ga qarang.
- **Ma'lumotlar** (`web/public/data/`, `web/public/reports/`, `data/`) —
  Creative Commons Attribution 4.0 (CC BY 4.0). Foydalanganda manba sifatida
  «CA-IT Rank ochiq manba indeksi» ko'rsatiladi.
- Uchinchi tomon manbalari o'z litsenziyalari ostida qoladi; ro'yxati
  [`data/registers_manifest.json`](data/registers_manifest.json) da.

---

## In brief (English)

CA-IT Rank is an open-source index of Central Asian universities' IT research,
innovation and digital maturity, built **only from open sources** — no data is
requested from the universities themselves. This repository holds the scoring
engine (Python + DuckDB), the web platform (React + Vite + TypeScript), the
published open-data package and the PDF reports.

Zero cycle (technical trial), publication period 2021–2025: 293 organisations
screened, 115 scored across Uzbekistan, Kazakhstan, Kyrgyzstan, Tajikistan and
Turkmenistan, on 13 indicators in 5 pillars. Each indicator is scored relative
to the league's 95th percentile; uncertainty is estimated with a 1000-iteration
Monte Carlo simulation and published as a 95 % confidence interval. The
university operating the ranking does not appear in the table.

Methodology (Uzbek): [`docs/nizom_yakuniy.md`](docs/nizom_yakuniy.md).
Code licence: MIT. Data licence: CC BY 4.0.
