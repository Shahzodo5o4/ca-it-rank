# Konnektorlar — holati va ishlatish yo'riqnomasi

Nizom v5.1, 4-ilova. Barcha manbalar ochiq va tekin; obuna, autentifikatsiya
yoki API kaliti talab qilinmaydi.

## Holat

| Manba | Indikatorlar | Nominal ball | Holat |
|---|---|---|---|
| **OpenAlex** | 1 (P1, P2), 2, 3, 5, 10, 11, 12, 14 (qisman) | **58** | ✅ yozildi |
| **Scimago** | 1 (P3–P6), 6 (D) | — | ✅ yozildi |
| **ROR API** | 14 (ror_completeness), §14, §21 | — | ✅ yozildi |
| Crossref + Retraction Watch + DOAJ | 6 | 8 | ⬜ |
| DBLP + CORE Portal | 4 | 7 | ⬜ |
| Zenodo + Software Heritage + GitHub | 7 | 6 | ⬜ |
| WIPO Patentscope + Espacenet | 8 | 7 | ⬜ |
| icpc.global + ctftime.org | 9 | 7 | ⬜ |
| **DNS/TLS/eduroam/OpenDOAR skaneri** | 13 | **7** | ✅ yozildi |

OpenAlex konnektori 14 ta indikatordan 8 tasini va 100 balldan 58 tasini
qamraydi, web-skaner yana 7 ballni, ROR esa 14-indikatorning qolgan chorak
qismini beradi — **jami 65 ball to'liq o'lchanadi**. Qolgan 35 ball to'rtta
mustaqil konnektorda (4, 6, 7, 8, 9-indikatorlar).

Web-skaner OpenAlex ga umuman tegmaydi, shuning uchun uni OpenAlex kvotasi
tugagan paytda ham ishlatsa bo'ladi.

---

## OpenAlex konnektori

### Nima hal qilindi

Probe README si `PP(top 10 %)` ni «bu skriptda hisoblanmaydi» deb qayd etgan
edi: fan sohasi × yil kesimida normallashtirilgan persentil butun OpenAlex
korpusini talab qiladi deb hisoblangan.

Aslida OpenAlex buni har bir nashr uchun tayyor holda beradi:

```json
"citation_normalized_percentile": {
  "value": 0.99623826,
  "is_in_top_1_percent": true,
  "is_in_top_10_percent": true
}
```

Bu bitta maydon **3-indikatorni to'liq** (9 ball) va **1-indikatorning P1, P2
qismini** ochadi. Aynan 3-ilova talab qilgan normallashtirish.

### Bitta o'tishda nima yig'iladi

Konnektor har bir universitet nashrlarini **bir marta** o'qiydi va o'ndan ortiq
hisoblagichni to'ldiradi. Har bir indikator uchun alohida so'rov yuborish
so'rovlar sonini sakkiz barobar oshirar va PALL har joyda bir xil bo'lishiga
kafolat bermas edi.

| Chiqadigan qiymat | Manba maydoni |
|---|---|
| TA (≥1, ≥2, ≥3 variantlari) | `authorships[].author.id` + affiliatsiya |
| PALL, IT ulushi, faol yillar | nashrlar oqimi |
| P1, P2, P_top10 | `citation_normalized_percentile` |
| P3–P6 (kvartillar) | `primary_location.source.issn` → Scimago |
| C (iqtiboslar) | `cited_by_count` |
| P_OA | `open_access.is_oa` |
| P_MO, P_XOR | hammualliflarning `country_code` |
| P_TOP | hammualliflarning ID si ∩ global top-500 |
| ORCID / DOI / ROR ulushlari | `author.orcid`, `doi`, `institutions[].ror` |
| R (qaytarib olingan) | `is_retracted` |
| BSK | `institutions[].ror` va `raw_affiliation_strings` |

### O'z-o'ziga iqtiboslar

3-ilova 2-indikatordan universitetning **o'z affiliatsiyasidan kelgan**
iqtiboslarni chiqarishni talab qiladi. OpenAlex buni tayyor bermaydi, shuning
uchun konnektor ikkinchi o'tish qiladi: universitetning **barcha** nashrlarini
(har qanday soha, hisobot yili oxirigacha) o'qiydi va ularning
`referenced_works` ro'yxati IT to'plamiga necha marta ishora qilganini sanaydi.

Bu qimmat — tsikl vaqtini taxminan ikki barobar oshiradi. `--no-self-citations`
bilan o'chirish mumkin, lekin u holda cheklov `Provenance.note` ga yoziladi va
skript ogohlantirish chiqaradi. **Haqiqiy tsiklda o'chirib bo'lmaydi.**

### BSK cheklovi (24-band)

24-band BSK ni `(N_ror + 0,7·N_nom + 0,4·N_dav) / N_jami` deb belgilaydi.
**OpenAlex nashrni universitetga qanday bog'laganini oshkor qilmaydi** — ROR
orqalimi, nom orqalimi, bilib bo'lmaydi.

Konnektor taxminiy hisoblaydi: tashkilot yozuvida ROR ID bo'lsa — ROR
bog'lanishi, faqat ro'yxatdagi nom varianti mos kelsa — nom bog'lanishi.
`N_dav` (22-bandga muvofiq qo'lda tasdiqlangan da'volar) hozircha 0.

Bu **taxmin, o'lchov emas.** Aniq BSK uchun Crossref metadatasidan har bir DOI
bo'yicha affiliatsiyadagi ROR ID ni tekshirish kerak — bu alohida konnektor.
Shu sababli hozircha BSK haqiqiy qiymatdan yuqoriroq chiqadi va 40-banddagi
ishonch oraliqlari haqiqiydan torroq bo'ladi. **Buni natijalar bilan birga
oshkor qilish shart (9-band).**

---

## Ishga tushirish

### 1. Scimago jadvalini yuklab olish (bir marta)

```
https://www.scimagojr.com/journalrank.php?out=xls&year=2025
```

Faylni `data/scimagojr_2025.csv` sifatida saqlang. Skript uni **hech qachon
o'zi yuklab olmaydi**: Scimago o'tgan yillarni qayta ko'rib chiqadi, va
harakatlanuvchi manba 29-banddagi takrorlanuvchanlik kafolatini buzadi.
Yuklab olish — aniq va qayd etiladigan qadam.

### 2. Ma'lumot yig'ish

```bash
# tez sinov — 3 ta universitet, o'z-o'ziga iqtiboslarsiz (2-3 daqiqa)
python scripts/collect_openalex.py --mailto siz@pochta.uz \
    --countries UZ --limit 3 --no-self-citations

# to'liq tsikl (1-3 soat, o'z-o'ziga iqtiboslar bilan 2-6 soat)
python scripts/collect_openalex.py --mailto siz@pochta.uz \
    --scimago data/scimagojr_2025.csv
```

`--mailto` majburiy: OpenAlex «polite pool» uchun. Haqiqiy pochtangizni yozing —
so'rovlar tezroq va barqarorroq bajariladi.

Har bir javob `cache/openalex/` ga yoziladi. Skript to'xtatilsa, keyingi safar
o'tilgan qism keshdan bir necha soniyada o'tadi. **Kesh ochiq ma'lumotlar
paketining bir qismi** (43-band): u bilan har kim natijani noldan qayta
hisoblashi mumkin.

### 3. Hisoblash

```bash
python scripts/run_cycle.py --db out/cycle.duckdb --iterations 1000
```

Yig'ish va hisoblash ataylab ajratilgan: qayta hisoblash tarmoqsiz bajarilishi
kerak — 29-bandga muvofiq mustaqil uchinchi tomon aynan shunday qiladi.

---

## Keyingi konnektorlar uchun eslatma

`catrank/connectors/base.py` dagi `HttpSource` kesh, qayta urinish, polite
pauza va javob xeshini beradi. Yangi konnektor faqat quyidagilarni qilishi
kerak:

1. `HttpSource` yaratish;
2. o'z hisoblagichlarini to'ldirish;
3. `RawInputs` ro'yxatini qaytarish — har biri `Provenance` bilan.

**Eng muhim qoida:** konnektor qamramaydigan indikator uchun `RawInputs`
umuman qaytarilmasligi kerak. Nol qiymat qaytarish 36-band a) bandidagi
qamrovni soxta 100 % ga chiqaradi va indikator bo'sh ma'lumot ustida
faollashadi. `None` — «o'lchab bo'lmadi», `0` — «o'lchandi va nolga teng».


---

## Web-skaner (13-indikator)

### Nima uchun bu indikator alohida

3-ilova uni «indeksdagi eng manipulyatsiyaga chidamli ko'rsatkich» deb ataydi
va sabab tuzilmaviy: 100 ballning hammasi **tashqaridan** o'lchanadi.
Universitetdan hech narsa so'ralmaydi va u hech narsani o'zi e'lon qilmaydi.
Xodimlar sonini oshirib ko'rsatish mumkin, DNSSEC holatini esa yo'q.

### Olti mezon

| Mezon | Ball | Qanday o'lchanadi |
|---|---|---|
| eduroam a'zoligi | 25 | eduroam.org ochiq ro'yxati (qo'lda yuklanadi) |
| IPv6 (AAAA yozuvi) | 15 | DNS so'rovi |
| TLS bahosi A yoki A+ | 20 | skanerning o'z TLS qo'l siqishuvi |
| DNSSEC yoqilgani | 15 | dnspython yoki `dig +dnssec` |
| HSTS + CSP + X-Content-Type | 10 | HTTP HEAD sarlavhalari |
| Ochiq repozitoriy / OAI-PMH | 15 | OpenDOAR / ROAR (qo'lda yuklanadi) |

### TLS bahosi qanday qo'yiladi

Qualys uslubidagi to'liq baholash tashqi xizmatni talab qiladi — bu 10-bandni
buzadi (har bir manba tekin va uchinchi shaxs tomonidan takrorlanadigan
bo'lishi shart). Shu sababli baho skanerning **o'zi o'rnatgan ulanishdan**
chiqariladi va qoida kodda ochiq yozilgan:

```
F   qo'l siqishuv muvaffaqiyatsiz, sertifikat yaroqsiz yoki muddati o'tgan
C   TLS 1.0 yoki 1.1 qabul qilinadi
B   faqat TLS 1.2
A   TLS 1.3
A+  TLS 1.3 + sertifikat kamida 30 kun amal qiladi
```

3-ilova 20 ballni A yoki A+ da beradi.

### Ishga tushirish

```bash
python scripts/scan_web.py --db out/cycle.duckdb \
    --eduroam data/eduroam_domains.txt \
    --repositories data/opendoar_domains.txt
```

Skaner OpenAlex kollektori saqlagan universitetlarni o'qiydi va natijani xuddi
shu bazaga yozadi. Domenlar ROR yozuvidan olinadi; `--domains ror_id,domain`
CSV bilan qo'lda berish yoki ustidan yozish mumkin.

Bir vaqtda 8 ta domen skanerlanadi (`--workers`). Bu tezlik chegarasini
buzmaydi: bular mustaqil hostlar, bitta API emas.

### Muhim qoida

Ro'yxat yuklanmagan bo'lsa, mezon **nol emas, `None`** qaytaradi. eduroam
ro'yxati yo'qligi «universitet a'zo emas» degani emas — bu «biz tekshirmadik»
degani. Domen umuman javob bermasa, 13-indikator uchun hech qanday `RawInputs`
yozilmaydi va 36-band a) uni qamrovsiz deb hisoblaydi.


---

## ROR konnektori (§14, §21, 14-indikator)

ROR — butun indeksning tayanchi. 14-band ROR ID ga ega bo'lishni indeksga
kirishning **yagona sharti** qilib qo'ygan, 2-band esa uni «barcha
bibliometrik bog'lanishning yagona asosi» deb ataydi.

### Uchta natija

**1. Layoqatlilik (14-band).** ROR da ro'yxatdan o'tgan, turi «Education»,
qamrab olingan mamlakatda, faol domenga ega. Bularning birortasi bajarilmasa
tashkilot indeksga **umuman kirmaydi** — bu 15-banddagi «Rivojlanayotgan
ishtirokchi» maqomidan kuchliroq natija: u ro'yxatda ballsiz turadi, 14-bandda
yiqilgan esa ro'yxatda ham yo'q.

**2. 14-indikatorning `ror_completeness` mezoni (25 ball).** 3-ilova to'rtta
elementni sanaydi — nom variantlari, domen, tashkilot turi, geografik
ma'lumot — va ballni «to'liqlik ulushiga **mutanosib**» berishni talab qiladi.
Ya'ni bu ha/yo'q emas, kasr: uchtasi bor bo'lsa 0,75 → 18,75 ball.

**3. Affiliatsiya nomlari reyestri (21-band).** ROR biladigan barcha nom
variantlari: qisqartmalar, boshqa tillardagi yozuvlar, eski nomlar. 21-band
kotibiyatdan bu ro'yxatni tsikldan tsiklga saqlash va to'liq e'lon qilishni
talab qiladi — ROR aynan shu ro'yxatning boshlanishi.

### Nima uchun 25 ball ko'p emas

Bu indeksdagi yagona joy bo'lib, unda universitetdan **to'liq o'zi
boshqaradigan** narsani yaxshilash so'raladi va yaxshilash uning o'z natijasini
o'lchanadigan darajada ko'taradi. To'liq ROR yozuvi BSK ni oshiradi, BSK esa
40-bandga muvofiq **barcha boshqa indikatorlarning** ishonch oralig'ini
toraytiradi. Bu 3-ilova ataylab qurgan rag'bat va ayni paytda II fazaning
texnik sharti (61-band).

### Ikkita konnektor bitta indikatorda

14-indikatorning to'rt mezonidan uchtasi OpenAlex dan, bittasi ROR dan keladi.
Shu sababli **har bir konnektor faqat o'zi o'lchagan narsani yozadi**: OpenAlex
`ror_completeness` kalitini umuman qo'shmaydi, `None` ham yozmaydi. Ombor xom
qiymatlarni nom bo'yicha birlashtiradi, demak `None` yozilsa u ROR ning
qiymatini o'chirib yuborardi — qaysi konnektor keyin ishlaganiga qarab natija
o'zgarardi. Kalitni tashlab ketish tartibga bog'liqlikni yo'q qiladi.

### Ishga tushirish

```bash
python scripts/enrich_ror.py --db out/cycle.duckdb
```

ROR besh daqiqada 2000 ta so'rovga ruxsat beradi — butun mintaqa bir necha yuz,
ya'ni cheklovga yaqin ham kelmaydi. OpenAlex kvotasidan mustaqil.

Chiqadigan fayllar:

```
out/cycle-0_ror_completeness.json     — har bir universitet bo'yicha to'liqlik va
                                        qaysi element yetishmayotgani
out/cycle-0_affiliation_registry.csv  — 21-banddagi nom variantlari reyestri
out/cycle-0_ineligible.tsv            — 14-band bo'yicha chiqib ketganlar
out/cycle-0_ror_not_found.json        — ROR da topilmaganlar
```

### To'g'ri tartib

```
collect_openalex.py  →  enrich_ror.py  →  scan_web.py  →  run_cycle.py
```

ROR domenlarni to'ldiradi, web-skaner esa aynan shu domenlarsiz ishlay olmaydi.


### Nol tsikl skaneri aniqlagan narsalar (2026-08-08, 53 domen)

| Mezon | Ball | O'tdi | Yiqildi | O'lchanmadi |
|---|---|---|---|---|
| eduroam | 25 | — | — | 53 (ro'yxat yuklanmagan) |
| IPv6 | 15 | 6 | 47 | 0 |
| TLS A/A+ | 20 | 39 | 12 | 2 |
| DNSSEC | 15 | 4 | 49 | 0 |
| Xavfsizlik sarlavhalari | 10 | 3 | 48 | 2 |
| OAI-PMH repozitoriy | 15 | 7 | 46 | 0 |

Eng yuqori natija — `ektu.kz`, 50/100. Eng past — sertifikati yaroqsiz va
repozitoriysi topilmagan sakkiz universitet, 0/100.

TLS baholari: A+ = 37, A = 2, B = 4, **F = 8**, yetib bo'lmadi = 2.

**Ikkita xulosa metodologik ahamiyatga ega.**

*Birinchisi — bitta nosozlik uchun ikki marta jazo.* Sertifikati yaroqsiz
8 ta domenda sarlavha tekshiruvi ham yiqilardi, chunki `urllib` ulanishni
rad etadi. Natijada universitet 20 ball (TLS) + 10 ball (sarlavhalar) = 30
ballni bitta muammo uchun yo'qotardi, ustiga ikkinchisi «o'lchanmagan» deb
yozilardi — aslida biz sarlavhalarni **o'qimagan** edik, ular yo'q emas edi.

Tuzatildi: sertifikat tekshiruvi yiqilsa, sarlavhalar tekshirilmagan ulanish
orqali qayta o'qiladi. Bu ulanishdan hech narsa ishonchli deb qabul
qilinmaydi — faqat sarlavha nomlari sanaladi, sertifikat muammosi esa
`grade_tls` da allaqachon baholangan. 3-ilova bu ikkisini alohida mezon deb
belgilagan, demak ular alohida o'lchanishi kerak.

*Ikkinchisi — «HTTPS umuman yo'q» va «biz yeta olmadik» bir xil emas.* Ilgari
443-portga ulanmagan har qanday domen «o'lchanmagan» bo'lardi. Endi farqlanadi:

| Holat | Natija | Sabab |
|---|---|---|
| DNS yozuvi yo'q | o'lchanmagan | domen haqida hech narsa o'lchab bo'lmaydi |
| DNS bor, 443 rad etadi | **F** | universitetda HTTPS yo'q — bu sozlama, bo'shliq emas |
| DNS bor, qo'l siqishuv yiqildi | **F** | host javob berdi, zamonaviy TLS ni uddalay olmadi |
| Vaqt tugadi | o'lchanmagan | bizning va ularning orasidagi devor ularning aybi emas |

*Uchinchi kuzatuv, tuzatishni talab qilmaydi.* 53 tadan 47 tasida IPv6 yo'q va
DNSSEC (o'lchanganda) ehtimol deyarli hech kimda yo'q. Bu 13-indikatorning
mintaqada yaxshi farqlash qobiliyatiga ega ekanini ko'rsatadi — 36-band c)
sharti bemalol bajariladi.
