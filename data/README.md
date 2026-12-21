# data/ — qo'lda yuklanadigan manba fayllari

Bu yerdagi fayllar skript tomonidan **avtomatik yuklab olinmaydi**. Sababi
29-bandda: manba o'zgarib tursa, natijani qayta hisoblab bo'lmaydi. Har bir
fayl bir marta yuklab olinadi, tsikl davomida o'zgartirilmaydi va ochiq
ma'lumotlar paketi bilan birga e'lon qilinadi (43-band).

## scimagojr_YYYY.csv — jurnal kvartillari, **har yil uchun bittadan**

**Kerak:** 1-indikator, P3–P6 (Q1/Q2/Q3/Q4 jurnallaridagi maqolalar) va
6-indikatorning `D` kirishi. Usiz 1-indikator (10 ball) 36-band a) bo'yicha
faollashtirilmaydi.

**Har yil uchun alohida fayl kerak.** Hisobot davri 2021–2025, ya'ni besh fayl:

```
https://www.scimagojr.com/journalrank.php?out=xls&year=2021
https://www.scimagojr.com/journalrank.php?out=xls&year=2022
https://www.scimagojr.com/journalrank.php?out=xls&year=2023
https://www.scimagojr.com/journalrank.php?out=xls&year=2024
https://www.scimagojr.com/journalrank.php?out=xls&year=2025
```

Fayllarni `data/scimagojr_2021.csv` … `data/scimagojr_2025.csv` nomlari bilan
saqlang. Skript yilni fayl nomidan o'zi topadi — qo'shimcha bayroq kerak emas,
`--scimago data/scimagojr_2025.csv` yetarli.

Fayl `.xls` kengaytmasi bilan yuklansa ham, ichi aslida **vergul-nuqta bilan
ajratilgan CSV**. Kengaytmani o'zgartirish yetarli.

**Nima uchun bir emas, besh fayl.** Jurnalning kvartili o'zgarib turadi.
2021-yilda Q1 bo'lgan, 2025-yilga kelib Q3 ga tushgan jurnalda chop etgan
muallif bitta jadval ishlatilganda Q3 oladi — ya'ni o'sha paytda mavjud
bo'lmagan ma'lumot bilan baholanadi. Xato bir tomonga yo'naltirilgan: muallif
jurnalning keyingi pasayishi uchun jazolanadi.

6-indikatorning `D` kirishida bu yanada qattiqroq. 2024-yilda ro'yxatdan
chiqarilgan jurnalning 2021-yilgi maqolasi bitta jadval bilan
«to'xtatilgan manbadagi maqola» bo'lib qoladi va **2 koeffitsiyent** bilan
jazolanadi — nashr paytida butunlay to'g'ri bo'lgan tanlov uchun.

**Yil topilmasa** eng yaqin mavjud nashr ishlatiladi va bu almashtirish
provenance ga yoziladi — 29-band uchun qaysi jadval qaysi raqamni bergani
ma'lum bo'lishi shart. Faqat bitta fayl berilsa, u butun davrga qo'llanadi va
skript bu haqda ogohlantiradi.

**Tekshirish:**

```bash
python -c "from catrank.connectors.scimago import load_scimago_by_year as L; \
t = L({y: f'data/scimagojr_{y}.csv' for y in range(2021, 2026)}); \
print('\n'.join(t.notes())); print('ISSN:', len(t))"
```

---

## eduroam_domains.txt — eduroam a'zoligi

**Kerak:** 13-indikator, 25 ball (eng katta bitta mezon).
Usiz bu mezon «o'lchanmagan» deb qayd etiladi — universitet a'zo emas deb
hisoblanmaydi.

**MUAMMO — bu manba 10-bandga javob bermaydi.** eduroam.org bulk yuklab
olinadigan ro'yxat bermaydi: faqat dinamik xarita xizmati
(`monitor.eduroam.org/map_service_loc.php`) bor, u mashina o'qiy oladigan
barqaror interfeys emas. 2-band «ochiq manba» ni «mashina o'qiy oladigan va
har qanday uchinchi shaxs tomonidan mustaqil takrorlanishi mumkin bo'lgan»
deb belgilaydi — bu shartga javob bermaydi.

Hozircha ro'yxat **qo'lda** tuziladi. Milliy federatsiyalar:

| Mamlakat | Federatsiya |
|---|---|
| Qozog'iston | KazRENA |
| Qirg'iziston | KRENA |
| O'zbekiston | UzSciNet |
| Tojikiston | TARENA |

Har birining saytidan ishtirokchi muassasalar ro'yxatini oling va domenlarini
yozing. Ro'yxat va uning olingan sanasi 43-bandga muvofiq ochiq paket bilan
birga e'lon qilinadi.

**Metodologiya qo'mitasi uchun savol:** eduroam a'zoligi 13-indikatorning eng
katta bitta mezoni (25 ball), lekin uni takrorlanadigan ochiq manbadan o'lchab
bo'lmaydi. Uni saqlash, almashtirish yoki ballini boshqa mezonlarga
taqsimlash — qaror kerak (45-band).

**Format:** har qatorda bitta domen, `#` dan keyingisi izoh.

```
# eduroam ishtirokchilari, yuklab olingan 2026-08-08
tuit.uz
nu.edu.kz          # Nazarbayev University
kaznu.kz
```

Domen ostki domenlarga ham mos keladi: `tuit.uz` yozilsa, `lib.tuit.uz` ham
a'zo hisoblanadi.

## opendoar_domains.txt — ixtiyoriy

**Kerak emas.** 3-ilova mezonni «ochiq institutsional repozitoriy **yoki
OAI-PMH interfeysi**» deb yozgan, va skript ikkinchi yo'lni tanlaydi: har bir
universitet domenida OAI-PMH interfeysi bevosita qidiriladi.

Nima uchun bu yaxshiroq:

- **Litsenziya muammosi yo'q.** OpenDOAR endi Jisc «Open policy finder» ga
  ko'chgan va **CC BY-NC-ND** litsenziyasi ostida. ND — hosila asar
  yaratilmaydi. Undan olingan ro'yxatni 43-bandga muvofiq **CC BY 4.0** ochiq
  paket ichida tarqatish litsenziyani buzadi.
- **10-bandga mos.** Har kim xuddi shu tekshiruvni takrorlay oladi, hech
  qanday kalit yoki ro'yxatdan o'tish kerak emas.
- **Haqiqiy narsani o'lchaydi.** Reyestrda yozilganini emas, interfeys
  ishlayotganini tekshiradi.

Agar baribir reyestr ro'yxatini bermoqchi bo'lsangiz — format yuqoridagi bilan
bir xil, va reyestrda topilgan universitet uchun OAI-PMH qidirilmaydi.

Qidiriladigan yo'llar: `/oai`, `/oai/request` (DSpace 5–6),
`/server/oai/request` (DSpace 7), `/cgi/oai2` (EPrints),
`/index.php/index/oai` (OJS), plus `repository.`, `library.`, `elibrary.`,
`dspace.` ostki domenlari.

---

## core_ranking.csv — konferensiyalar reytingi

**Kerak:** 4-indikator (7 ball). Usiz indikator «o'lchanmagan» bo'ladi.

**Yuklab olish:** `https://portal.core.edu.au/conf-ranks/` sahifasida qidiruv
maydonini **bo'sh qoldiring**, «Search by: All» qo'ying, «Source» dan nashrni
tanlang va «Export» tugmasini bosing. Ro'yxatdan o'tish shart emas.

**Ikkita nashr kerak.** CORE har yili chiqmaydi — 2021–2025 davrini ikkita
nashr qamraydi:

| nashr | qaysi yillarni boshqaradi |
|---|---|
| CORE2021 | 2021–2022 |
| CORE2023 | 2023–2025 |

Fayllarni `data/core_ranking_2021.csv` va `data/core_ranking_2023.csv` deb
saqlang. Skript `data/core_ranking*.csv` naqshiga mos hamma faylni yuklaydi.

**Nashr yili fayl nomidan emas, faylning ichidan olinadi** — CORE eksporti har
qatorda o'z nashrini yozadi (`CORE2023`). Shuning uchun noto'g'ri nomlangan
fayl noto'g'ri yil sifatida o'qilmaydi.

Scimago dagi katta effekt bu yerda takrorlanmaydi: Scimago jurnallarni
jadvaldan o'chiradi, CORE esa konferensiyalarni saqlab, faqat darajasini
o'zgartiradi. Mintaqada jami 13 ta reytingli maqola bor, ya'ni farq bir-ikki
maqoladan oshmaydi. Qoida baribir qo'llanadi, chunki u izchil bo'lishi kerak:
«nashr paytida amalda bo'lgan nashr» bitta reyestr uchun amal qilib,
ikkinchisi uchun amal qilmasligi asoslanishi kerak bo'lardi, asos esa yo'q.

Format: sarlavhasiz CSV — `id, nom, qisqartma, nashr, daraja, FoR kodlari`.
Loader sarlavhali variantni ham qabul qiladi.

**Nol tsiklda o'lchangan natija.** Butun mintaqaning besh yillik IT nashrida
CORE A*/A darajasidagi konferensiyalar:

| konferensiya | maqolalar |
|---|---|
| AAAI | 2 |
| IROS | 2 |
| INFOCOM | 1 |

Jami **5 ta maqola, 107 ta universitet bo'ylab**. Eng katta konferensiya
manbasi — ICISCT (Toshkent), 388 maqola, CORE da reytinglanmagan.

Demak 4-indikator Kref = 0 sababli 36-band b) bo'yicha o'chiriladi. Bu
kutilgan natija va konnektor aynan shuning uchun qurilgan: **o'lchangan nol**
bilan **o'lchanmagan** o'rtasidagi farq bu tizimning asosiy tamoyili.
42-band indikator nima uchun faol emasligini e'lon qilishni talab qiladi, va
«o'lchadik, 5 ta maqola topdik» degan javob mintaqadagi IT tadqiqoti haqidagi
xulosa; «konnektor qurilmadi» esa biz haqimizdagi e'tirof.

**Cheklov.** Mintaqaning 1303 ta konferensiya maqolasidan 680 tasi kitob
seriyasi orqali chiqqan (LNCS, LNNS, CCIS). OpenAlex bunday nashr uchun
seriya nomini yozadi, konferensiya nomini emas — ya'ni ularning darajasini
aniqlab bo'lmaydi. Bunday maqolalar nolga emas, «tekshirilmagan» ga
yoziladi va ulushi hisobotda ko'rsatiladi.

---

## retraction_watch.csv — chaqirib olingan maqolalar

**Kerak:** 6-indikator, `R` kirishi. Formulada koeffitsiyenti **3** — indeksdagi
eng og'ir jazo. Bitta chaqirib olingan maqola uchta indekslanmagan maqolaga
teng.

**Yuklab olish:**

```
https://api.labs.crossref.org/data/retractionwatch?siz@pochta.uz
```

Retraction Watch bazasi 2023-yildan beri Crossref orqali **CC0** litsenziyasi
ostida ochiq. Ro'yxatdan o'tish kerak emas, faqat URL oxiriga pochtangizni
qo'shasiz. Taxminan 60 000 qator.

**Nima uchun OpenAlex ning `is_retracted` bayrog'i yetarli emas.** U noshir
chaqirib olish xabarnomasini Crossref ga yuborgan va OpenAlex uni o'zlashtirgan
bo'lsagina to'ldiriladi. Ko'p holatda bu zanjir uzilib qoladi. Ikki manba
**birlashtiriladi** — biri ikkinchisini bekor qilmaydi.

**Nol tsiklda o'lchangan.** 27 116 ta DOI li maqola bo'yicha:

| | soni |
|---|---|
| ikkala manbada ham | 139 |
| faqat OpenAlex bayrog'ida | 99 |
| faqat Retraction Watch da | **0** |

Ya'ni bu mintaqada OpenAlex bayrog'i Retraction Watch ni to'liq qamrab oladi va
undan tashqari 99 ta holatni ko'rsatadi. Reyestrni qo'shish `R` ni
o'zgartirmadi — lekin bu munosabat keyingi tsiklda boshqacha bo'lishi mumkin,
shuning uchun ikkala manba ham saqlanadi.

Nima uchun birlashma to'g'ri: OpenAlex ning `is_retracted` bayrog'i Crossref
ning `update-to` munosabatlaridan keladi, Crossref esa Ilova 3 da 6-indikator
uchun **nomma-nom ko'rsatilgan manba**. Ya'ni birlashma = Crossref ∪ Retraction
Watch, ikkalasi ham Nizomda nomlangan.

---

## DBLP — nashr maydonlari tekshiruvi

**Kerak:** 6-indikator, `U` kirishi (hech qaysi reyestrda yo'q manbalardagi
maqolalar).

**Fayl kerak emas.** Avval DBLP ning butun indeksini yuklab olish rejalashtirilgan
edi — bu noto'g'ri yondashuv bo'lib chiqdi. Indeks sahifalari yuztadan
bo'lingan, markupi esa shartnoma emas: DBLP bitta tegni o'zgartirsa, scraping
**jimgina** nol natija qaytaradi. Reyestr uchun bu eng yomon buzilish turi.

Kerakli savol ancha kichik. Nashr maydoni bu kodgacha faqat DOAJ **va** Scimago
dan o'tmagan bo'lsagina yetib keladi — butun mintaqa bo'ylab bu bir necha yuz
nom, o'n minglab emas. Shuning uchun har biri DBLP ning hujjatlashtirilgan
`search/venue/api` interfeysi orqali so'raladi va javob diskka yoziladi:

```
cache/dblp/dblp_venue_verdicts.json
```

Ikkinchi ishga tushirishda **bitta ham so'rov yuborilmaydi**. 29-band aynan
shuni talab qiladi — kesh ochiq ma'lumotlar paketi bilan birga tarqaladi va
har kim natijani tarmoqsiz qayta hisoblaydi.

**Javob berilmagan so'rov `None` qaytaradi — `False` emas.** Bizning
tarmog'imizdagi muammo universitetning jazosiga aylanmasligi kerak. Bunday
maqolalar `U` ga qo'shilmaydi, «tekshirilmagan» deb belgilanadi.

**Muzlatilgan fayl afzalroq.** Agar sizda DBLP nomlari ro'yxati bo'lsa, uni
`--dblp` bilan bering — har satrda bitta nom yoki `name,issn` ustunli CSV.
Muzlatilgan surat 29-band uchun jonli so'rovdan kuchliroq pozitsiya, chunki u
o'zgarmaydi. Fayl berilsa, jonli so'rov umuman ishlatilmaydi.

Jonli so'rovni butunlay o'chirish: `--no-dblp-lookup`.

---

## student_competitions.csv — talaba musobaqalari (9-indikator)

**Kerak:** 9-indikator (7 ball). Ustunlar:
`ror_id, tier, year, team, evidence_url, confirmed_on, ctftime_team_id, note`

`tier` uchta qiymatdan biri: `icpc_world_finals`, `icpc_regional`, `ctftime`.

**Nima uchun e'lon qilinadi, avtomatik olinmaydi.** Ikkala manba ham
**jamoalarni** nomlaydi, universitetni emas. CTFtime jamoa yozuvida mamlakat va
nom bor, affiliatsiya maydoni esa umuman yo'q — O'zbekistonning 2025-yildagi
ikkita reytingli jamoasi «ChiLL Chain» va «shaptoli», va ma'lumotda ularning
qaysi universitetga tegishli ekani yozilmagan. ICPC jamoani muassasa nomi bilan
juftlaydi, lekin erkin matn sifatida.

Ya'ni natijadan universitetga o'tishni manbadan chiqarib bo'lmaydi. Uni baribir
chiqarish — qaysi jamoa qaysi raqobatchiniki ekanini taxmin qilish — 28-band
oldini olish uchun mavjud bo'lgan ixtiyoriylik, va reyting operatorining o'zi
ham shu jadvalda. 22-band bu holatni allaqachon boshqaradi: universitet da'vo
qiladi, kotibiyat tasdiqlaydi, dalil havolasi esa e'lon qilinadi.

**Da'vo tekshiriladi.** Konnektor e'lon qilingan CTFtime o'rnini CTFtime ning
o'z reytingiga solishtiradi va tasdiqlanmagan da'voni rad etadi. ICPC uchun
ochiq interfeys yo'q, shuning uchun u yerda tekshiruv — kotibiyat tasdig'i va
e'lon qilingan dalil havolasi; bu ochiq aytiladi, nazarda tutilmaydi.

**Nol tsiklda o'lchangan.** CTFtime bo'yicha O'zbekistonda 2025-yilda ikkita
jamoa top-500 ichida (162 va 172-o'rin). Ularning universitetlari e'lon
qilinmaguncha 9-indikator uchun hisobga olinmaydi.

---

## confirmed_zeros.csv — tekshirilgan yalpi nollar

`run_cycle` barcha ishtirokchilarda nol bo'lgan kirish qiymatini ogohlantirish
sifatida ko'rsatadi, chunki yalpi nol deyarli har doim yuklanmagan manba
alomati. Ammo ba'zan u haqiqatan fakt bo'ladi.

Sababi tekshirilgach, natijani shu faylga yozing — keyingi tsiklda u
ogohlantirish emas, **tasdiqlangan xulosa** bo'lib chiqadi.

Nima uchun bu kerak: sababi ma'lum bo'lgan ogohlantirish har tsiklda
takrorlansa, o'quvchi butun bo'limni o'tkazib yuborishga o'rganadi — shu
jumladan haqiqatan yangi bo'lgan qatorni ham. 42-band esa indikator nima
uchun faol emasligini baribir e'lon qilishni talab qiladi.

Ustunlar: `indicator, input, finding, checked_on`.

---

## Nima uchun bu fayllar avtomatik yuklanmaydi

Hammasi bitta sababga borib taqaladi: **29-band** har qanday uchinchi shaxs
natijani noldan qayta hisoblay olishini talab qiladi. Agar skript har ishga
tushganda ro'yxatni qaytadan yuklasa, ro'yxat esa o'zgargan bo'lsa — ikki
hisoblash turlicha chiqadi va butun takrorlanuvchanlik kafolati yo'qoladi.

Shu sababli har bir fayl bir marta yuklab olinadi, tsikl davomida
o'zgartirilmaydi va **ochiq ma'lumotlar paketi bilan birga e'lon qilinadi**
(43-band). Fayl nomi va yuklab olingan sana natija provenance siga yoziladi.
