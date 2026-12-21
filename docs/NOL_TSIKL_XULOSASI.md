# Nol tsikl xulosasi — hisoblash yadrosi aniqlagan metodologik defektlar

**Sana:** 2026-08-07
**Kod:** `catrank 0.1.0`
**Ma'lumot:** `openalex_probe/results/natijalar.csv` (o'lchov sanasi 2026-07-28)
**Nizom:** v5.1 (ochiq manba redaksiyasi)
**Snapshot SHA-256:** `6d6c2dc516b9948589962deee0c3e7974cdca686af36b5216cb6cd24acf68bc1`

Nizomning 60-bandi nol tsiklni «hisoblashning texnik sinovi» deb belgilaydi va
uning natijalarini e'lon qilishni taqiqlaydi. Quyidagilar — shu sinov aniqlagan
narsalar. **Bir defekt kritik va Nizomga o'zgartirish kiritilmasdan 1-tsiklga
o'tish mumkin emas.**

---

## 1. KRITIK — Faollashtirish kvorumi mavjud emas

### Nima bo'ldi

Hozircha faqat to'rtta indikator uchun konnektor mavjud (5, 10, 11 va 14 qisman).
36-band ularni to'g'ri faollashtirdi, qolgan o'nta indikatorni to'g'ri o'chirdi,
37-band vaznlarni to'g'ri qayta taqsimladi va yig'indi 100 ballda saqlandi.
**Hisoblash yadrosi Nizomga to'liq muvofiq ishladi.** Muammo natijada:

| Indikator | Nominal Bm | Qayta taqsimlashdan keyin | O'sish |
|---|---|---|---|
| 5 — Ochiq kirish ulushi | 8 | **44,00** | 5,5 barobar |
| 10 — Mintaqaviy hamkorlik | 7 | 18,67 | 2,7 barobar |
| 11 — Xalqaro hamkorlik | 5 | 13,33 | 2,7 barobar |
| 14 — Ochiq identifikatorlar | 5 | 24,00 | 4,8 barobar |

Ustunlar bo'yicha: I → 0, II → 44, III → 0, IV → 32, V → 24.

### Natija

Reyting o'z predmetini o'lchashni to'xtatdi:

| O'rin (113 tadan) | Universitet | Ball |
|---|---|---|
| 1 | Kazakh-American University (PALL = 33) | 85,58 |
| 2 | Korkyt Ata Kyzylorda State University | 84,76 |
| … | | |
| 79 | Nazarbayev University (PALL = 2063) | 58,70 |
| **112** | **Toshkent axborot texnologiyalari universiteti (IT ulushi 55 %)** | **44,52** |

Umumiy ball bilan nashrlar soni o'rtasidagi korrelyatsiya: **r(ball, ln PALL) = −0,22**.
Ya'ni indeks hozir *kichik bo'lishni* mukofotlamoqda.

### Nima uchun bu tasodifiy emas

Faol qolgan to'rttala indikator ham ULUSH ko'rinishida (3-ilova, 3-izoh). Ulush
indikatorlari maxrajga bog'liq emas, lekin **kichik maxrajda beqaror**: 33 ta
nashri bor universitetda ochiq kirish ulushi 70 % bo'lishi oson, 2 000 ta
nashri bor universitetda esa qiyin. Mahsuldorlik va ta'sirni o'lchaydigan
I ustun (36 ball) butunlay o'chgani uchun bu beqarorlikni muvozanatlaydigan
hech narsa qolmadi.

Bundan tashqari — **6-ilovaning 5-bo'limi 5-indikator (ochiq kirish) sifat
bilan MANFIY korrelyatsiyada ekanini allaqachon qayd etgan.** Qayta taqsimlash
aynan shu indikatorni indeksdagi eng katta vaznga (44 ball) ko'tardi.

### Nizomdagi bo'shliq

37-band vaznni qayta taqsimlash qoidasini beradi, lekin **qayta taqsimlashning
yuqori chegarasi yo'q** va **tsiklni to'xtatish sharti yo'q**. Nizomda quyidagi
savollarga javob yo'q:

- Nechta indikator faol bo'lishi shart?
- Nominal vaznning necha foizi faol bo'lishi shart?
- Bitta indikator o'z nominal Bm sidan necha barobar oshishi mumkin?
- Butun ustun o'chganda natija e'lon qilinaveradimi?

29-band «mos kelmaslik aniqlansa tsikl to'xtatiladi» deydi, lekin bu faqat
mustaqil qayta hisoblash haqida. Ma'lumot yetishmasligi bo'yicha bunday shart yo'q.

### Taklif — Nizomga 36¹-band qo'shish

> **36¹-band. Faollashtirish kvorumi.**
> Tsikl natijalari faqat quyidagi barcha shartlar bajarilganda e'lon qilinadi:
> a) kamida **8 ta** indikator faollashtirilgan bo'lishi;
> b) faollashtirilgan indikatorlarning **nominal vaznlari yig'indisi kamida 60 ball**
>    bo'lishi;
> c) besh ustunning kamida **to'rttasida** kamida bitta faol indikator bo'lishi;
> d) «IT ilmiy mahsuldorligi va ta'siri» ustunida (I) kamida bitta indikator
>    faollashtirilgan bo'lishi — bu ustunsiz indeks o'z predmetini o'lchamaydi.
>
> Shartlardan biri bajarilmasa, natijalar e'lon qilinmaydi. Universitetlarga
> faqat ularning xom ko'rsatkichlari va bog'lanish hisoboti yuboriladi.

### Taklif — 37-bandga qayta taqsimlash shifti qo'shish

> Qayta taqsimlash natijasida indikatorning amaldagi vazni uning 3-ilovadagi
> nominal Bm sidan **ikki barobardan** ortiq bo'la olmaydi. Bu chegaradan
> oshadigan qism boshqa ustunlar o'rtasida ularning vaznlariga mutanosib
> taqsimlanadi.

Ikki barobar chegarasi joriy tsiklda 5-indikatorni 44 ball o'rniga 16 ball bilan
cheklagan bo'lardi.

**Kodda holati:** kvorum tekshiruvi hali qo'shilmagan — Nizom qarori kutilmoqda.
Shift `settings.yaml` ga `max_redistribution_factor` sifatida bir qator bilan
qo'shiladi.

### 1a. Nazorat tajribasi — bitta I ustun indikatorini yoqish nima beradi

Mavjud o'lchovda 2-indikator (iqtiboslar) uchun ma'lumot bor edi: probe o'rtacha
iqtibosni saqlagan, demak `C = o'rtacha × PALL`. Uni yoqib, tsikl qayta
hisoblandi. Bu haqiqiy ma'lumot, taxmin emas.

| | Faqat 4 indikator | 2-indikator qo'shilgach |
|---|---|---|
| Faol indikatorlar | 5, 10, 11, 14 | **2**, 5, 10, 11, 14 |
| I ustun vazni | 0 | 27 (36 dan cheklangan) |
| Eng katta shishish | 5,5× (5-indikator) | 3,2× (5-indikator) |
| **r(ball, ln PALL)** | **−0,223** | **−0,110** |
| Nazarbayev University | 79-o'rin | 48-o'rin |
| O'zMU | 76-o'rin | 55-o'rin |
| TATU | 112-o'rin | 105-o'rin |
| 1-o'rin | Kazakh-American (PALL = 33) | Atyrau Oil & Gas (PALL = 36, TA = 7) |

**Xulosa:** bitta I ustun indikatori korrelyatsiyani yarmiga tushirdi, lekin
buzilishni yo'q qilmadi. Birinchi o'rinda hamon 36 ta nashri va 7 ta faol
muallifi bor universitet turibdi. **Demak muammoni faqat konnektorlar bilan hal
qilib bo'lmaydi — kvorum bandi ham kerak.** Ikkalasi ham zarur:

- **Konnektorlar** I ustunning to'liq 36 ballini ochadi va shishishni tabiiy
  ravishda kamaytiradi;
- **Kvorum va shift** ma'lumot yetishmagan har qanday kelajakdagi tsiklda
  (masalan, manba vaqtincha ishlamay qolganda) shu buzilishning takrorlanishini
  strukturaviy ravishda taqiqlaydi.

Diqqat: bu tajribadagi 2-indikator o'z-o'ziga iqtiboslardan tozalanmagan
(3-ilova buni talab qiladi) — shu sababli raqamlar yo'nalishni ko'rsatadi,
yakuniy qiymat emas. To'liq konnektor buni to'g'ri hisoblaydi.

---

## 2. JIDDIY — 37-banddagi «tarkib himoyasi» qoidasi so'zma-so'z o'qilganda ziddiyatli

37-banddagi MAJBURIY qutisi: «qayta taqsimlash natijasida ustun ichida ulush
ko'rinishidagi indikatorlarning ulushi 30 foizdan pastga tushmasligi kerak».

O'lchov ko'rsatadiki, bu chegara **hech narsa o'zgarmasdan turib buzilgan**:

| Ustun | Ulush indikatorlari | Ustun vazni | Ulush foizi |
|---|---|---|---|
| I | 3 (9 ball) | 36 | **25,0 %** ❌ |
| II | 5, 6 (16 ball) | 22 | 72,7 % ✅ |
| III | — | 14 | **0,0 %** ❌ |
| IV | 10, 11, 12 (16 ball) | 16 | 100,0 % ✅ |
| V | — | 12 | **0,0 %** ❌ |

Qoida maqsadi — «ustun mazmuni qayta taqsimlash natijasida o'zgarib ketishining
oldini olish». Boshlang'ich holatda ishga tushadigan qoida bu maqsadga xizmat
qila olmaydi.

### Kodda qo'llanilgan talqin

    required_fraction = min(30 %, baseline_fraction)

Ya'ni: agar ustun 30 % dan yuqori boshlangan bo'lsa — 30 % dan pastga tushmaydi;
agar pastroq boshlangan bo'lsa — boshlang'ich darajasidan pastga tushmaydi.
Bu boshlang'ich holatda mutlaqo ishga tushmaydi va faqat qayta taqsimlash
tarkibni haqiqatan o'zgartirganda ta'sir qiladi.

**Tekshirilgan:** 3-indikator o'chirilganda I ustun 36 → 27 ballga tushadi va
ozod bo'lgan 9 ball boshqa ustunlarga o'tadi — 1, 2 va 4-indikatorlar
(TA maxrajli) o'z nominal vaznida qoladi. Aynan qoida ko'zlagan natija.

**Talab:** Metodologiya va ma'lumotlar qo'mitasi 45-bandga muvofiq ushbu
talqinni tasdiqlashi yoki chegarani qayta belgilashi kerak.

Yana bir aniqlanmagan nuqta: 13 va 14-indikatorlar (mezonlar yig'indisi) ham
o'lchamga bog'liq emas, lekin 3-ilovaning 3-izohi ULUSH indikatorlarini faqat
3, 5, 6, 10, 11, 12 deb sanaydi. Kod so'zma-so'z ro'yxatga amal qiladi
(`size_independent_kinds: [share]`), lekin buni Nizomda aniq yozish kerak.

---

## 3. JIDDIY — «Doimiy faol» indikator Kref siz ballanmaydi

3-ilova 6, 13 va 14-indikatorlarni «Doimiy faol» deb belgilaydi. Ammo 34-band
ballni `Bm × K / Kref` formulasi bilan hisoblaydi. Agar ushbu indikator bo'yicha
hech qanday ma'lumot bo'lmasa (13-indikator, nol tsikl: DNS/TLS skaneri hali
yozilmagan) yoki barcha qiymat nolga teng bo'lsa, Kref aniqlanmaydi yoki nolga
teng bo'ladi — 34-band qo'llanilmaydi.

Nizom bu holatni hal qilmaydi.

**Kodda qo'llanilgan yechim:** bunday indikator faollashtirilmaydi va sabab
audit iziga hamda faollashtirish hisobotiga yoziladi. 38-banddagi «qiymat
yo'qligi nol natijani anglatadi» qoidasi bu yerda qo'llanilmaydi, chunki u
alohida universitet haqida, butun liga haqida emas.

**Taklif:** 3-ilovaga izoh qo'shish — «Doimiy faol» degani 36-band a), c) va d)
shartlaridan ozod qilinganini anglatadi, lekin Kref > 0 sharti barcha indikatorlar
uchun majburiy.

---

## 4. O'RTACHA — «O'lchanmagan» va «o'lchandi, noldan iborat» farqlanmagan

13-indikator olti mezondan iborat. Agar universitet eduroam a'zosi bo'lmasa —
bu 0 ball, va bu **o'lchov natijasi**. Agar skaner umuman ishlamagan bo'lsa —
bu ma'lumot yo'qligi. Ikkalasi ham «0» ko'rinishida saqlansa, 36-band a)
bandidagi qamrov sun'iy ravishda 100 % ko'rsatiladi va indikator bo'sh ma'lumot
ustida faollashadi.

Nol tsiklda aynan shu sodir bo'ldi va hisoblash nolga bo'lish bilan to'xtadi.

**Kodda qo'llanilgan yechim:** birorta mezon o'lchanmagan bo'lsa — indikator
o'lchanmagan (`None`); kamida bittasi o'lchangan bo'lsa — qolganlari 0 ball.

**Taklif:** 4-ilova 4-bo'limidagi majburiy maydonlar ro'yxatiga `measured`
bayroqini qo'shish, `status` maydonidan alohida.

---

## 4a. JIDDIY — Yetib bo'lmaydigan domen mezonlar yig'indisi ichida

### Nima aniqlandi

53 ta domen skanerlandi. Parallel o'tish, keyin chala qolganlar uchun bittalab
36 soniyalik qayta urinish. Shundan keyin ham **uchta domen javob bermadi**:
`uib.kz`, `nspi.uz`, `sdu.edu.kz` (qisman).

### Muammo

13-indikator — mezonlar yig'indisi. Uning ichida o'lchanmagan mezon nol ball
beradi. Demak domeni javob bermagan universitet TLS (20) va sarlavhalar (10)
bo'yicha 30 ballni **bizning skanerimiz yeta olmagani uchun** yo'qotadi, o'z
sozlamasi uchun emas.

38-band «faollashtirilgan indikator bo'yicha qiymat topilmasa, ball 0 ga
tenglashtiriladi» deydi. Lekin bu band alohida universitet haqida va u
indikator **butunlay** o'lchanmagan holatni ko'zda tutadi. Mezonlar yig'indisi
ichidagi qisman o'lchanmaslik holati Nizomda umuman ko'rilmagan.

### Nima uchun oson yechim yo'q

Uch variant bor va uchalasi ham muammoli:

| Variant | Muammo |
|---|---|
| Hozirgidek: o'lchanmagan mezon = 0 ball | universitet bizning nosozligimiz uchun jazolanadi |
| Faqat o'lchangan mezonlar bo'yicha ballash va masshtablash | **manipulyatsiya vektori**: skanerni bloklab, faqat o'tgan mezonlar bo'yicha baholanish mumkin |
| Butun indikatorni o'lchanmagan deb belgilash | amalda natija bir xil — universitet baribir nol oladi |

Ikkinchi variant eng «adolatli» ko'rinadi, lekin u 8-banddagi
«manipulyatsiyaga strukturaviy chidamlilik» tamoyilini buzadi.

### Nima qilindi

Kod barcha imkoniyatni tugatadi: parallel o'tish → ketma-ket qayta urinish →
uch barobar uzun kutish → hostname nomuvofiqligida `www.` bilan urinish.
Shundan keyingina «o'lchanmadi» deb yoziladi. Hisobot har bir mezon uchun
«o'tdi / yiqildi / o'lchanmadi» ni alohida ko'rsatadi va qisman o'lchash
holatini `PARTIAL` deb ogohlantiradi.

### Taklif

Yetib bo'lmagan domenlar ro'yxati 46-bandga muvofiq dastlabki natijalar bilan
birga universitetning **o'ziga yuboriladi** — u geobloklash yoki vaqtinchalik
nosozlik ekanini tushuntirib, 47-band a) bandiga muvofiq e'tiroz bildirishi
mumkin. Bu Nizomdagi mavjud mexanizm va yangi band talab qilmaydi.

Metodologiya qo'mitasi hal qilishi kerak: qayta urinishlardan keyin ham javob
bermagan domen 14-band d) bandidagi «faol rasmiy internet domeni» shartini
bajarganmi?

---

## 4b. O'lchov natijasi — 13-indikator yaxshi farqlaydi

| Mezon | Ball | O'tdi | Yiqildi | O'lchanmadi |
|---|---|---|---|---|
| eduroam | 25 | — | — | 53 |
| IPv6 | 15 | **6** | 47 | 0 |
| TLS A/A+ | 20 | **39** | 12 | 2 |
| DNSSEC | 15 | **4** | 49 | 0 |
| Xavfsizlik sarlavhalari | 10 | **3** | 48 | 2 |
| OAI-PMH repozitoriy | 15 | **7** | 46 | 0 |

**Uslubiy kuzatuv.** Repozitoriy mezonida dastlab 53 tadan atigi 2 tasi
topilgan edi. Sabab o'lchov usulida: mavjud bo'lmagan ostki domenlarga
sarflangan so'rovlar qidiruv budjetini tugatar va haqiqiy repozitoriylar
tekshirilmasdan qolardi. Ostki domenlarni oldindan DNS orqali tekshirish
natijani **2 dan 7 ga** ko'tardi. Yetarlicha qidirmaslik betaraf xato emas —
u «biz yaxshi qidirmadik» ni «universitetda repozitoriy yo'q» ga aylantiradi.

Bu 14-indikator bilan keskin farq qiladi: ROR to'liqligi o'rtacha **98,2 %**,
ya'ni u universitetlarni deyarli farqlamaydi. 13-indikator esa farqlaydi —
IPv6 da 6/53, DNSSEC da 4/53, sarlavhalarda 3/53. 36-band c) sharti bemalol
bajariladi.

**Aniqlangan xavfsizlik holati** (natijalar bilan birga e'lon qilinadi):
8 ta universitet sertifikati qat'iy tekshiruvdan o'tmaydi. Ulardan biri —
`ferpi.uz` — **muddati o'tgan sertifikat**, bu bahsga o'rin qoldirmaydi.
Qolganlari oraliq sertifikat zanjiri to'liq emas: brauzer buni o'zi to'ldirib
yashiradi, qat'iy tekshiruv esa yo'q.

---

## 5. TASDIQLANDI — 33-banddagi Kref qoidasi ishlaydi

O'lchangan Kref qiymatlari 6-ilovadagi 95-protsentillar bilan mos keldi:

| Indikator | 6-ilova (160 nomzod) | Kod (113 layoqatli) | Farq |
|---|---|---|---|
| 5 — Ochiq kirish | 88,6 | 88,76 | +0,2 % |
| 10 — Mintaqaviy hamkorlik | 9,1 | 9,30 | +2,2 % |
| 11 — Xalqaro hamkorlik | 69,9 | 70,30 | +0,6 % |

Farq kutilgan: 33-band d) bandiga muvofiq kod faqat layoqatli 113 ta
universitetni oladi, 6-ilova esa barcha nomzodlar bo'yicha hisoblagan.
**Bu 33-band d) bandining to'g'ri qo'llanilayotganining tasdig'i.**

Chetlashgan qiymat sinovi ham o'tdi: 500 barobar chetlashgan qiymat Kref ni
30 barobardan kam o'zgartiradi (maksimum olinganida 500 barobar o'zgargan
bo'lardi).

---

## 6. TASDIQLANDI — Takrorlanuvchanlik

- Bir xil snapshot + bir xil konfiguratsiya + bir xil seed → bayt-bayt bir xil
  natija (Monte-Karlo ishonch oraliqlari bilan birga).
- Snapshot SHA-256 xeshi ma'lumot, konfiguratsiya va kod versiyasini birga
  qamraydi — ulardan birortasi o'zgarsa `verify()` rad etadi.
- Xom qiymatlar hech qachon ustiga yozilmaydi; har bir o'zgarish yangi versiya.

29 va 43-bandlardagi talablar bajarildi.

---

## 7. Keyingi qadamlar (ustuvorlik bo'yicha)

| № | Ish | Kim | Blokerlik |
|---|---|---|---|
| 1 | 36¹-band (kvorum) va 37-band shifti bo'yicha qaror | Metodologiya qo'mitasi | **1-tsiklni bloklaydi** |
| 2 | 37-banddagi 30 % talqinini tasdiqlash | Metodologiya qo'mitasi | 1-tsiklni bloklaydi |
| 3 | OpenAlex konnektori: 1, 2, 3, 12-indikatorlar + BSK | Ishlab chiqish | I ustunni ochadi |
| 4 | DNS/TLS/eduroam skaneri: 13-indikator | Ishlab chiqish | V ustunni to'ldiradi |
| 5 | ROR konnektori: 14-indikatorning qolgan 50 ball mezoni | Ishlab chiqish | |
| 6 | Crossref + Retraction Watch + DOAJ: 6-indikator | Ishlab chiqish | |
| 7 | DBLP + CORE: 4-indikator | Ishlab chiqish | |
| 8 | Zenodo/SWH/GitHub, Patentscope, ICPC/CTFtime: 7, 8, 9 | Ishlab chiqish | III ustunni ochadi |
| 9 | Sezgirlik tahlili moduli (44-band) | Ishlab chiqish | |
| 10 | Ochiq ma'lumotlar paketi va statik sayt (43-band) | Ishlab chiqish | |

**Muhim:** 3-raqamli ish (OpenAlex konnektori) eng katta ta'sirga ega — u
I ustunning 36 ballini ochadi va 1-bandda tasvirlangan buzilishni bartaraf
etadi. Uni birinchi navbatda qilish kerak.
