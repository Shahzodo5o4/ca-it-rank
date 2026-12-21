# -*- coding: utf-8 -*-
"""CA-IT Rank NIZOM — rasmiy shablon (v4 uslubi) bo'yicha .docx va .md yaratish."""
import docx
from docx.shared import Pt, Cm, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION, WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = 'Times New Roman'

# ---------------------------------------------------------------- HUJJAT MATNI
# ('h1', matn)            – bob sarlavhasi (markazda, qalin)
# ('h2', matn)            – ustun sarlavhasi
# ('p',  matn)            – band matni (kenglikka tekislangan, 1 sm xatboshi)
# ('i',  matn)            – ichki ro'yxat bandi
# ('f',  matn)            – formula (markazda, kursiv)
# ('t',  [sarlavhalar], [qatorlar])
# ('ilova', raqam, sarlavha_satrlari, tur_so'zi)
# ('pb',)                 – sahifa uzilishi

DOC = [
 ('h1', '1-bob. Umumiy qoidalar'),

 ('p', '1. Mazkur Nizom Markaziy Osiyo IT universitetlari reytingini (Central Asia IT University Ranking – CA-IT Rank) tashkil etish, ma’lumotlarni yig‘ish, tekshirish, ballarni hisoblash, natijalarni e’lon qilish va murojaatlarni ko‘rib chiqish tartibini belgilaydi.'),
 ('p', '2. Reyting O‘zbekiston, Qozog‘iston, Qirg‘iziston, Tojikiston va Turkmaniston Respublikalari hududidagi oliy ta’lim tashkilotlarining (bundan buyon matnda – universitet) axborot texnologiyalari sohasidagi ilmiy, innovatsion va raqamli faoliyatini qamrab oladi.'),
 ('p', '3. Reytingning maqsadi – mintaqada ochiq fan amaliyotini, xalqaro identifikatorlardan (ROR, ORCID, DOI) foydalanishni va ilmiy halollikni rag‘batlantirish hamda IT sohasidagi natijalarni har qanday shaxs mustaqil tekshira oladigan ma’lumotlar asosida taqqoslashdan iborat.'),
 ('p', '4. Ushbu Nizomda quyidagi asosiy tushunchalar qo‘llaniladi:'),
 ('i', 'hisobot davri – natijalarni shakllantirishda inobatga olinadigan besh kalendar yil (hisobot yili va undan oldingi to‘rt yil);'),
 ('i', 'reyting tsikli – ma’lumot yig‘ish, hisoblash, dastlabki natijalarni taqdim etish, murojaatlarni ko‘rib chiqish va yakuniy natijalarni e’lon qilishning to‘liq davri (bir yil);'),
 ('i', 'IT doirasi – 2-ilovada belgilangan ilmiy yo‘nalishlar majmui;'),
 ('i', 'IT nashr – IT doirasiga kiruvchi, hisobot davrida chop etilgan va universitetga bog‘langan ilmiy nashr;'),
 ('i', 'PALL – universitetning hisobot davridagi IT nashrlari soni (qaytarib olingan maqolalar chiqarib tashlangan holda);'),
 ('i', 'TA – faol IT mualliflar soni: hisobot davrida universitet nomidan kamida ikkita IT nashrda qatnashgan mualliflar;'),
 ('i', 'C – universitetning hisobot davridagi IT nashrlariga olingan iqtiboslar soni (o‘z-o‘ziga iqtibos chiqarib tashlangan holda);'),
 ('i', 'ko‘rsatkich (K) – indikator bo‘yicha 3-ilovadagi formula asosida hisoblangan xom raqamli qiymat;'),
 ('i', 'ball (I) – ko‘rsatkich asosida ushbu Nizomning 6-bobiga muvofiq hisoblangan va indikator uchun belgilangan eng yuqori ball (Bm) bilan chegaralangan qiymat;'),
 ('i', 'mos yozuvlar qiymati (Kref) – indikator bo‘yicha eng yuqori ballga mos keladigan, liga bo‘yicha statistik usulda aniqlanadigan qiymat (42-band);'),
 ('i', 'ustun – bir-biriga yaqin indikatorlarni jamlovchi baholash yo‘nalishi;'),
 ('i', 'liga – ballari bir xil Kref ga nisbatan hisoblanadigan ishtirokchilar guruhi;'),
 ('i', 'indikatorni faollashtirish – indikatorning muayyan tsiklda hisob-kitobga kiritilishi to‘g‘risidagi qaror (43-band);'),
 ('i', 'muzlatish – hisoblashdan oldin ma’lumotlar to‘plamini o‘zgarmas holatga keltirish va uning SHA-256 nazorat yig‘indisini qayd etish;'),
 ('i', 'ROR ID – Research Organization Registry ochiq reyestridagi tashkilot identifikatori.'),
 ('p', '5. Reyting quyidagi tamoyillar asosida yuritiladi:'),
 ('i', 'a) tekshiriladigan ochiqlik – metodologiya, indikatorlar, vaznlar, hisoblash kodi va ma’lumotlar ochiq e’lon qilinadi, har qanday shaxs natijani noldan qayta hisoblashi mumkin;'),
 ('i', 'b) manba neytralligi – barcha ishtirokchilar uchun yagona indikatorlar, formulalar va manbalar qo‘llaniladi, obuna talab qiladigan yopiq manbalarga tayanilmaydi;'),
 ('i', 'c) mamlakatlararo taqqoslanuvchanlik – indikatorlar mamlakatlarning ta’lim va unvonlar tizimidagi farqlardan xoli bo‘lgan ochiq ma’lumotlardan olinadi;'),
 ('i', 'd) o‘lchamga moslashtirish – indikatorlarning aksariyati faol mualliflar soniga yoki nashrlar ulushiga nisbatan hisoblanadi;'),
 ('i', 'e) o‘lchash imkoniyati – ishonchli o‘lchab bo‘lmaydigan indikator tsiklda faollashtirilmaydi (43-band);'),
 ('i', 'f) takrorlanuvchanlik – har bir tsikl uchun ma’lumotlar muzlatiladi va ularning nazorat yig‘indisi e’lon qilinadi;'),
 ('i', 'g) barqarorlik – metodologiyadagi o‘zgarishlar kamida bir tsikl oldin e’lon qilinadi;'),
 ('i', 'h) manipulyatsiyaga qarshi himoya – barcha ko‘rsatkichlar universitetdan mustaqil manbalardan olinadi, anomaliyalar alohida tekshiriladi.'),
 ('p', '6. Ish tillari. Nizomning rasmiy tili – o‘zbek tili. Platforma interfeysi va natijalar o‘zbek, ingliz va rus tillarida e’lon qilinadi. Universitetlarning xalqaro nomlanishi ROR reyestridagi yozuv bo‘yicha olinadi.'),

 ('h1', '2-bob. Boshqaruv va reyting operatori'),

 ('p', '7. Boshqaruv kengashi ushbu Nizomga o‘zgartirish kiritish, indikator vaznlarini tasdiqlash va yillik kalibrlash natijalarini ma’qullash vakolatiga ega.'),
 ('p', '8. Metodologiya va ma’lumotlar qo‘mitasi indikatorlar, formulalar va manbalarning texnik holatini kuzatib boradi hamda har bir tsikl yakunida kalibrlash hisobotini Boshqaruv kengashiga taqdim etadi.'),
 ('p', '9. Audit va etika paneli e’tirozli holatlarni, shu jumladan identifikatorlarni manipulyatsiya qilish, soxta hammualliflik va shunga o‘xshash shubhali amaliyotlarni ko‘rib chiqadi.'),
 ('p', '10. Reyting operatori Muhammad al-Xorazmiy nomidagi Toshkent axborot texnologiyalari universitetining Milliy va xalqaro reytinglar bo‘limi hisoblanadi. Reyting operatori ma’lumot yig‘ish, hisoblash, platformani yuritish va ochiq ma’lumotlarni e’lon qilish uchun javob beradi.'),
 ('p', '11. Reyting operatorining ishtirok etmasligi. Manfaatlar to‘qnashuviga yo‘l qo‘ymaslik maqsadida reyting operatori vazifasini bajaruvchi universitet reyting jadvalida ishtirok etmaydi. Uning ko‘rsatkichlari umumiy tartibda o‘lchanadi va ochiq ma’lumotlar tarkibida e’lon qilinishi mumkin, biroq unga ball va o‘rin berilmaydi hamda u mos yozuvlar qiymatini (Kref) hisoblashda qatnashmaydi. Ushbu qoida reyting operatori o‘zgargan taqdirda ham saqlanib qoladi.'),
 ('p', '12. Reyting operatori hisoblash kodini, konfiguratsiya fayllarini va yig‘ilgan javoblarning nusxasini ochiq saqlaydi. Har bir tsikl natijasi uchinchi shaxs tomonidan mustaqil qayta hisoblanishi mumkin bo‘lishi shart.'),

 ('h1', '3-bob. Ishtirok etish shartlari'),

 ('p', '13. Layoqatlilik mezonlari. Universitet quyidagi barcha mezonlarga javob berishi lozim:'),
 ('i', 'a) ROR reyestrida qayd etilgan va tashkilot turi «education» sifatida ko‘rsatilgan bo‘lishi;'),
 ('i', 'b) faoliyat yuritayotgan rasmiy veb-saytga (domenga) ega bo‘lishi;'),
 ('i', 'c) ushbu Nizomning 2-bandida ko‘rsatilgan mamlakatlardan birida joylashgan bo‘lishi;'),
 ('i', 'd) oliy harbiy yoki harbiylashtirilgan ta’lim muassasasi bo‘lmasligi.'),
 ('p', '14. Minimal chegaralar. Kichik sonli ma’lumot tasodifiy sakrashlarga olib kelmasligi uchun ball olish huquqi universitetga quyidagi barcha chegaralardan o‘tgan taqdirda beriladi:'),
 ('i', 'a) hisobot davridagi IT nashrlar soni – kamida 10 ta (PALL ≥ 10);'),
 ('i', 'b) faol IT mualliflar soni – kamida 5 nafar (TA ≥ 5);'),
 ('i', 'c) hisobot davrining kamida uch yilida IT nashri bo‘lishi;'),
 ('i', 'd) barcha sohalardagi nashrlarining kamida 10 foizi IT nashrlari bo‘lishi.'),
 ('p', '15. Ishtirokchilarning statuslari:'),
 ('i', 'a) ishtirokchi – ushbu Nizomning 13 va 14-bandlari shartlariga javob beruvchi universitet; unga ball va o‘rin beriladi;'),
 ('i', 'b) rivojlanayotgan ishtirokchi – 13-band shartlariga javob beradigan, biroq 14-banddagi chegaralardan o‘tmagan universitet; uning xom qiymatlari e’lon qilinadi, ball va o‘rin berilmaydi, Kref hisobiga kirmaydi;'),
 ('i', 'c) filial – bosh tashkilot bilan birgalikda o‘lchanadigan tashkilot (16-band); alohida ball olmaydi;'),
 ('i', 'd) layoqatsiz – 13-band shartlarini bajarmagan tashkilot;'),
 ('i', 'e) ishtirokdan chetlashgan – 18-bandga muvofiq reytingdan chiqqan yoki 11-bandga muvofiq ishtirok etmaydigan universitet.'),
 ('p', '16. Filiallar. ROR reyestridagi ierarxiyaga ko‘ra filial hisoblanuvchi yozuvlar bosh tashkilot bilan bitta o‘lchov birligiga birlashtiriladi: birgalikda yozilgan nashr ham, ikki tashkilotda faoliyat yurituvchi muallif ham ikki marta sanalmaydi. Faoliyati to‘xtatilgan filialning nashrlari faqat to‘xtatilgan yilga qadar hisobga olinadi.'),
 ('p', '17. Liga. Barcha ishtirokchilar yagona ligada taqqoslanadi.'),
 ('p', '18. Reytingdan chiqish. Universitet yozma murojaati asosida keyingi tsikldan boshlab reytingdan chiqishi mumkin. Reytingdan chiqqan universitetlarning ro‘yxati sababi ko‘rsatilgan holda ochiq e’lon qilinadi.'),

 ('h1', '4-bob. Ma’lumot manbalari siyosati'),

 ('p', '19. Ma’lumot manbalarining chegaralari. Ko‘rsatkichlar universitetlardan so‘ralmaydi. Hisob-kitobda faqat tashqi, mustaqil va mashina o‘qiy oladigan ochiq manbalardan olingan ma’lumotlar qo‘llaniladi. Universitet tomonidan taqdim etilgan hisobot, bayonnoma yoki jadval dalil sifatida qabul qilinmaydi. Ushbu cheklov metodologiyaning asosiy konstruktiv qoidasi hisoblanadi: agar indikatorni ochiq manbadan o‘lchash imkoni bo‘lmasa, u reytingga kiritilmaydi. Ushbu cheklov ball hisoblanadigan ko‘rsatkichlarga taalluqli. Universitet profilida ma’lumot uchun ko‘rsatiladigan umumiy ko‘rsatkichlar (talabalar, professor-o‘qituvchilar va IT bakalavriat ta’lim dasturlari soni) ball hisobiga kirmaydi; ular universitetning rasmiy sayti, akkreditatsiya hisoboti yoki davlat reyestridan olinadi yoki universitet kabineti orqali tasdiqlovchi hujjat bilan kiritiladi va har doim manbasi hamda sanasi bilan ko‘rsatiladi.'),
 ('p', '20. Asosiy manbalar 4-ilovada keltirilgan. Manbalar ro‘yxatiga o‘zgartirish Metodologiya va ma’lumotlar qo‘mitasining taklifi bo‘yicha, keyingi tsikl boshlanishidan oldin kiritiladi.'),
 ('p', '21. IT doirasi. Nashr OpenAlex mavzular tasnifi asosida IT nashr deb belgilanadi: nashrning asosiy yoki qo‘shimcha mavzularidan kamida bittasi 2-ilovadagi yo‘nalishlar ro‘yxatiga kirsa, u IT nashr hisoblanadi. Ro‘yxat tsikl boshida muzlatiladi va tsikl davomida o‘zgartirilmaydi.'),
 ('p', '22. Hisobot davri. Nashr va iqtibos ko‘rsatkichlari besh yillik davrni qamrab oladi. Veb-infratuzilma va identifikatorlarga oid ko‘rsatkichlar o‘lchov o‘tkazilgan sanadagi holat bo‘yicha qayd etiladi.'),
 ('p', '23. Muzlatish va takrorlanuvchanlik. Manbalardan olingan javoblarning nusxasi saqlanadi, tsikl ma’lumotlari muzlatiladi va ularning SHA-256 nazorat yig‘indilari e’lon qilinadi. Har bir qiymat uchun uning manbasi, so‘rovi va olingan sanasi qayd etiladi.'),
 ('p', '24. Bog‘lanish sifati. Nashrning universitetga bog‘lanishi ishonchliligiga qarab baholanadi: ROR identifikatori orqali bog‘langan bo‘lsa – 1,0; faqat tashkilot nomi bo‘yicha bog‘langan bo‘lsa – 0,7; universitetning o‘z da’vosi asosida bog‘langan bo‘lsa – 0,4 koeffitsient qo‘llanadi. Universitet bo‘yicha umumiy ko‘rsatkich 0,6 dan past bo‘lsa, natijaga ogohlantirish belgisi qo‘yiladi.'),
 ('p', '25. Istisnolar. Qaytarib olingan (retracted) maqolalar PALL tarkibidan chiqariladi, biroq ilmiy halollik indikatorida hisobga olinadi. Yopiq yoki to‘lovli manbalardan olinadigan ma’lumotlar qo‘llanilmaydi.'),

 ('h1', '5-bob. Indikatorlar tizimi'),

 ('p', '26. Baholash 100 ballik shkalada, besh ustun va o‘n uchta indikator bo‘yicha amalga oshiriladi. Indikatorlarning to‘liq jadvali 3-ilovada keltirilgan.'),
 ('p', '27. Indikatorlar uch turga bo‘linadi: faol mualliflar soniga nisbatan hisoblanadigan, ulush (nashrlarning umumiy soniga nisbatan foiz) sifatida hisoblanadigan va mezonlar yig‘indisi asosida hisoblanadigan indikatorlar. 1, 2, 4 va 8-indikatorlarda natural logarifm qo‘llaniladi – bu bitta juda katta qiymatning shkalani egallab olishiga yo‘l qo‘ymaydi.'),

 ('h2', 'I ustun. IT ilmiy mahsuldorligi va ta’siri – 36 ball'),
 ('p', '28. 1-indikator. Sifat bo‘yicha vaznlangan mahsuldorlik – 10 ball.'),
 ('f', 'K1 = ln(1 + (10·P1 + 7·P2 + 5·P3 + 3·P4 + 2·P5 + 1·P6) / TA)'),
 ('i', 'P1 – o‘z sohasi va nashr yili bo‘yicha eng ko‘p iqtibos olingan 1 foizga kiruvchi nashrlar;'),
 ('i', 'P2 – keyingi 9 foiz, ya’ni 2–10 foiz oralig‘idagi nashrlar;'),
 ('i', 'P3, P4, P5, P6 – SCImago kvartili mos ravishda Q1, Q2, Q3, Q4 bo‘lgan nashrlar.'),
 ('p', 'Har bir nashr faqat o‘zining eng yuqori toifasida sanaladi: eng ko‘p iqtibos olingan 1 foizga kiruvchi nashr P2 ga ham, kvartil toifalariga ham qo‘shilmaydi. Kvartil nashr chop etilgan yildagi jadval bo‘yicha aniqlanadi.'),
 ('p', '29. 2-indikator. IT nashrlarining iqtiboslanishi – 10 ball.'),
 ('f', 'K2 = ln(1 + C / TA)'),
 ('p', 'Iqtiboslar sonini hisoblashda o‘z-o‘ziga iqtibos chiqarib tashlanadi.'),
 ('p', '30. 3-indikator. Yuqori ta’sirli nashrlar ulushi – PP(top 10%) – 9 ball.'),
 ('f', 'K3 = 100 · P_top10 / PALL'),
 ('p', 'Bu yerda P_top10 – o‘z sohasi va nashr yili bo‘yicha eng ko‘p iqtibos olingan 10 foizga kiruvchi nashrlar soni (eng yuqori 1 foiz ham shu tarkibga kiradi).'),
 ('p', '31. 4-indikator. Umumiy IT nashr mahsuldorligi – 7 ball.'),
 ('f', 'K4 = ln(1 + PALL / TA)'),

 ('h2', 'II ustun. Ochiq fan va ilmiy halollik – 22 ball'),
 ('p', '32. 5-indikator. Ochiq kirish ulushi – 10 ball.'),
 ('f', 'K5 = 100 · P_OA / PALL'),
 ('p', 'Bu yerda P_OA – ochiq kirishda chop etilgan IT nashrlar soni. Nashr faqat uning manbasi DOAJ, SCImago (Scopus) yoki DBLP reyestrlaridan birida indekslangan bo‘lsa sanaladi. Indekslanmagan manbadagi ochiq kirish ball bermaydi.'),
 ('p', '33. 6-indikator. Ilmiy halollik indeksi – 12 ball.'),
 ('f', 'K6 = 100 − min(100; 100 · (3·R + 2·D + U) / P_total)'),
 ('i', 'R – qaytarib olingan nashrlar (OpenAlex belgisi yoki Retraction Watch ma’lumoti bo‘yicha);'),
 ('i', 'D – indeksdan chiqarilgan manbalarda chop etilgan nashrlar;'),
 ('i', 'U – DOAJ, SCImago va DBLP reyestrlarining birortasida ham indekslanmagan manbalarda chop etilgan nashrlar;'),
 ('i', 'P_total – istisnolar qo‘llanilgunga qadar hisobga olingan barcha IT nashrlar.'),
 ('p', 'Q4 toifasidagi jurnallar muammoli manba hisoblanmaydi – ular 1-indikatorda allaqachon past vazn oladi.'),

 ('h2', 'III ustun. Innovatsiya va talabalar yutuqlari – 14 ball'),
 ('p', '34. 7-indikator. Kompaniyalar bilan hammualliflik – 7 ball.'),
 ('f', 'K7 = 100 · P_IND / PALL'),
 ('p', 'Bu yerda P_IND – kamida bitta hammuallifi OpenAlex tasnifi bo‘yicha «company» turidagi tashkilotga mansub bo‘lgan IT nashrlar soni.'),
 ('p', '35. 8-indikator. Talabalarning xalqaro musobaqalardagi natijalari – 7 ball.'),
 ('f', 'K8 = ln(1 + 9·A1 + 5·A2 + 3·A3)'),
 ('i', 'A1 – ICPC jahon finalida ishtirok etgan jamoalar;'),
 ('i', 'A2 – ICPC mintaqaviy finalida (Northern Eurasia) ishtirok etgan jamoalar;'),
 ('i', 'A3 – CTFtime yillik reytingida dunyo bo‘yicha eng yaxshi 500 talikka kirgan jamoalar.'),
 ('p', 'Ushbu indikator mutlaq qiymatda o‘lchanadi, chunki musobaqa o‘rinlari soni cheklangan va universitet hajmiga mutanosib emas. Ma’lumotlari foydalanuvchining o‘zi tomonidan kiritiladigan platformalar hisobga olinmaydi.'),

 ('h2', 'IV ustun. Mintaqaviy va xalqaro integratsiya – 16 ball'),
 ('p', '36. 9-indikator. Mintaqaviy ilmiy hamkorlik – 7 ball.'),
 ('f', 'K9 = ln(1 + P_MO) · 100 · P_MO / PALL'),
 ('p', 'Bu yerda P_MO – boshqa Markaziy Osiyo mamlakati universiteti bilan hammualliflikda chop etilgan IT nashrlar soni.'),
 ('p', '37. 10-indikator. Xalqaro ilmiy hamkorlik – 5 ball.'),
 ('f', 'K10 = ln(1 + P_XOR) · 100 · P_XOR / PALL'),
 ('p', 'Bu yerda P_XOR – mintaqadan tashqaridagi mamlakatlar tashkilotlari bilan hammualliflikda chop etilgan nashrlar soni.'),
 ('p', '38. 11-indikator. Yetakchi ilmiy markazlar bilan hamkorlik – 4 ball.'),
 ('f', 'K11 = ln(1 + P_TOP) · 100 · P_TOP / PALL'),
 ('p', 'Bu yerda P_TOP – OpenAlex iqtibos ko‘rsatkichi bo‘yicha dunyodagi eng yirik 500 tashkilotdan biri bilan hammualliflikda chop etilgan nashrlar soni. Tashkilotlar ro‘yxati tsikl boshida e’lon qilinadi va muzlatiladi.'),

 ('h2', 'V ustun. Raqamli yetuklik va ochiq identifikatorlar – 12 ball'),
 ('p', '39. 12-indikator. Tarmoq va veb-infratuzilma yetukligi – 7 ball. Ko‘rsatkich 100 ballik mezonlar yig‘indisi sifatida hisoblanadi va natija 7 ballga keltiriladi:'),
 ('t', ['Mezon', 'Ball'], [
     ['Elektron pochta himoyasi: MX, SPF va DMARC yozuvlari', '25'],
     ['TLS konfiguratsiyasi bahosi A yoki A+', '20'],
     ['IPv6 qo‘llab-quvvatlanishi (AAAA yozuvi)', '15'],
     ['DNSSEC yoqilganligi', '15'],
     ['OpenDOAR yoki ROAR reyestridagi institutsional repozitoriy', '15'],
     ['Xavfsizlik sarlavhalari: HSTS, CSP, X-Content-Type-Options', '10'],
     ['Jami', '100'],
 ], [11.5, 5.0]),
 ('p', 'Barcha mezonlar tashqaridan, universitetdan hech qanday ma’lumot so‘ralmasdan o‘lchanadi. Takroriy urinishlarda ham o‘lchov natija bermasa, mezon bo‘yicha 0 ball qo‘yiladi va buning sababi qayd etiladi.'),
 ('p', '40. 13-indikator. Ochiq identifikatorlar va ma’lumot tayyorligi – 5 ball. Ko‘rsatkich 100 ballik mezonlar yig‘indisi sifatida hisoblanadi va natija 5 ballga keltiriladi:'),
 ('t', ['Mezon', 'Ball'], [
     ['ORCID identifikatoriga bog‘langan IT mualliflar ulushi', '30'],
     ['ROR reyestridagi yozuvning to‘liqligi', '25'],
     ['Affiliatsiyasida ROR ID ko‘rsatilgan nashrlar ulushi', '25'],
     ['DOI ga ega nashrlar ulushi', '20'],
     ['Jami', '100'],
 ], [11.5, 5.0]),

 ('h1', '6-bob. Ballarni hisoblash tartibi'),

 ('p', '41. Ko‘rsatkichni ballga aylantirish. Har bir indikator bo‘yicha ball quyidagicha hisoblanadi:'),
 ('f', 'I = min(Bm · K / Kref; Bm)'),
 ('p', 'Mos yozuvlar qiymati darajasiga yetgan universitet indikator bo‘yicha to‘liq ball oladi; undan yuqori natija qo‘shimcha ball bermaydi.'),
 ('p', '42. Mos yozuvlar qiymati (Kref). Kref ligadagi barcha qiymatlarning 95-protsentili sifatida (chiziqli interpolatsiya usulida) aniqlanadi. Ligada yigirmatadan kam universitet bo‘lsa, Kref eng yuqori uchta natijaning o‘rtacha qiymati sifatida olinadi. Kref ni hisoblashda rivojlanayotgan ishtirokchilar va ishtirokdan chetlashgan universitetlarning qiymatlari qatnashmaydi. Kref har bir tsiklda qayta hisoblanadi va e’lon qilinadi.'),
 ('p', '43. Indikatorni faollashtirish sharti. Indikator quyidagi to‘rt shart bir vaqtda bajarilgan taqdirdagina hisob-kitobga kiritiladi:'),
 ('i', 'a) ligadagi universitetlarning kamida 70 foizida o‘lchangan qiymat mavjud;'),
 ('i', 'b) o‘lchangan qiymatlarning kamida 50 foizi bir-biridan farq qiladi;'),
 ('i', 'c) Kref indikator uchun belgilangan minimal darajadan past emas;'),
 ('i', 'd) ligada kamida oltita universitet bor.'),
 ('p', '8-indikator uchun qo‘shimcha shart qo‘llanadi: kamida beshta universitetda A1 va A2 qiymatlari yig‘indisi noldan katta bo‘lishi lozim.'),
 ('p', '44. Vaznni qayta taqsimlash. Faollashtirilmagan indikatorning bali o‘sha ustundagi faol indikatorlar o‘rtasida ularning nominal vazniga mutanosib ravishda qayta taqsimlanadi. Indikatorning amaldagi vazni nominal vaznidan ikki barobardan ortiq oshmaydi. Qayta taqsimlashdan so‘ng ustun vaznining kamida 30 foizi universitet hajmiga bog‘liq bo‘lmagan (ulush) indikatorlarida qolishi shart. Ustun ichida bu shartni bajarish imkoni bo‘lmasa, ortiqcha vazn boshqa ustunlarga ularning vazniga mutanosib ravishda o‘tkaziladi.'),
 ('p', '45. Faollashtirilmagan indikatorlarning ro‘yxati va ularning har biri bo‘yicha sabab har bir tsiklda ochiq e’lon qilinadi.'),

 ('h1', '7-bob. Natijalar, o‘lchov aniqligi va o‘rinlar'),

 ('p', '46. Noaniqlik modeli. Har bir universitet uchun ming iteratsiyadan iborat Monte-Karlo simulyatsiyasi o‘tkaziladi: manbalardagi kichik xatoliklarning yakuniy ballga ta’siri baholanadi.'),
 ('p', '47. Ishonch oralig‘i. Simulyatsiya natijasida har bir universitet uchun 95 foizli ishonch oralig‘i hisoblanadi va yakuniy ball bilan birga e’lon qilinadi.'),
 ('p', '48. Statistik jihatdan farqlanmaydigan universitetlar. Ishonch oraliqlari kesishgan universitetlar statistik jihatdan farqlanmaydigan deb belgilanadi. Ularning o‘rinlari o‘rtasidagi farq ma’noli hisoblanmaydi va bu holat platformada hamda hisobotlarda ko‘rsatiladi.'),
 ('p', '49. O‘rin berish. Universitetlarga aniq o‘rin raqami beriladi. Ballari teng bo‘lgan universitetlar bir xil o‘rinni egallaydi. Mamlakatlar kesimidagi o‘rin ham shu tartibda hisoblanadi.'),
 ('p', '50. Sezgirlik tekshiruvi. Har bir tsiklda natijaning barqarorligi tekshiriladi: indikator vaznlari ±20 foizga o‘zgartirilgan, faol muallif ta’rifi bir, ikki va uchta nashr variantlarida olingan hamda hisobot davri bir yilga surilgan holatlarda natija qayta hisoblanadi. Ikki indikator o‘rtasidagi korrelyatsiya 0,90 dan oshsa, ular bir xil xususiyatni o‘lchayotgan sifatida qayd etiladi va navbatdagi kalibrlashda ko‘rib chiqiladi.'),
 ('p', '51. Natijalarni nomlash qoidasi. Natijalar «CA-IT Rank ochiq manba indeksi» nomi bilan e’lon qilinadi. Ularni «Markaziy Osiyoning eng yaxshi universitetlari» yoki universitetning umumiy reytingi sifatida taqdim etishga yo‘l qo‘yilmaydi: indeks faqat IT sohasidagi, ochiq manbalardan o‘lchanadigan ko‘rsatkichlarni baholaydi.'),

 ('h1', '8-bob. Ochiqlik, murojaat va audit'),

 ('p', '52. Ochiq ma’lumotlar. Har bir tsikl natijalari bilan birga quyidagilar e’lon qilinadi: yakuniy ballar va indikatorlar bo‘yicha ballar; xom kirish qiymatlari; har bir universitetga bog‘langan nashrlar ro‘yxati (OpenAlex identifikatori, DOI, nashr yili); yillik nashr va iqtibos ko‘rsatkichlari; universitetlarning manzillari; ustunlar izohi; faollashtirilmagan indikatorlar hisoboti. Ma’lumotlar CSV, XLSX va JSON formatlarida, CC BY 4.0 litsenziyasi asosida tarqatiladi.'),
 ('p', '53. Ma’lumotning kelib chiqishi. Har bir qiymat uchun uning manbasi, so‘rovi, olingan sanasi va javobning nazorat yig‘indisi saqlanadi hamda ochiq ma’lumotlar tarkibida beriladi.'),
 ('p', '54. Dastlabki natijalar. Yakuniy e’londan oldin universitetlarga dastlabki natijalar tanishib chiqish uchun taqdim etiladi.'),
 ('p', '55. Murojaat tartibi. Universitet o‘lchov natijasiga e’tiroz bildirsa, murojaat universitet kabineti orqali qabul qilinadi. Murojaatda dalil sifatida faqat ochiq manbalardagi yozuvga havola qilinadi (OpenAlex yoki ROR yozuvi, DOI, o‘lchov natijasi va shunga o‘xshashlar). Murojaat kelib tushgan sanadan e’tiboran belgilangan muddatda ko‘rib chiqiladi, natija va qarorning asosi ochiq qayd etiladi.'),
 ('p', '56. Tuzatishlar. Tasdiqlangan xatolik tuzatiladi va tuzatishlar jurnali ochiq yuritiladi: unda nima o‘zgargani, o‘zgarish sababi va sanasi ko‘rsatiladi. Xatolik manbada bo‘lsa, universitetga manba yozuvini (ROR, OpenAlex) to‘g‘rilash tavsiya etiladi.'),
 ('p', '57. Manipulyatsiyaga qarshi choralar. Identifikatorlarni, affiliatsiyani yoki musobaqa natijalarini sun’iy ravishda o‘zgartirishga urinish Audit va etika paneli tomonidan ko‘rib chiqiladi hamda keyingi tsiklda ishtirokdan chetlatishgacha bo‘lgan choraning qo‘llanilishiga sabab bo‘lishi mumkin.'),
 ('p', '58. Mustaqil tekshiruv. Har qanday uchinchi shaxs ochiq kod, ochiq konfiguratsiya va ochiq ma’lumotlar asosida natijalarni to‘liq qayta hisoblash huquqiga ega.'),

 ('h1', '9-bob. Yakuniy qoidalar'),

 ('p', '59. Nol tsikl. 2026-yildagi nol tsikl texnik sinov hisoblanadi; uning maqsadi – tizimni, manbalarni va formulalarni amalda tekshirish. Nol tsikl natijalari ochiq e’lon qilinadi, biroq rasmiy reyting sifatida qaralmaydi.'),
 ('p', '60. Birinchi rasmiy tsikl ushbu Nizom kuchga kirganidan keyin o‘tkaziladi va keyinchalik yiliga bir marta takrorlanadi.'),
 ('p', '61. O‘zgartirish tartibi. Indikator vaznlari, formulalar va chegaraviy qiymatlar faqat Boshqaruv kengashining qarori bilan, kalibrlash bayonnomasi asosida o‘zgartiriladi. Har bir o‘zgarish ushbu Nizomning 56-bandida nazarda tutilgan tuzatishlar jurnalida qayd etiladi va kamida bir tsikl oldin e’lon qilinadi.'),
 ('p', '62. Nizomning huquqiy tabiati. CA-IT Rank davlat reytingi emas va hech bir mamlakatning normativ-huquqiy hujjati hisoblanmaydi. Nizom reyting operatori, ishtirokchilar va boshqaruv organlari o‘rtasidagi munosabatlarni tartibga soladi. Nizom Boshqaruv kengashi tomonidan tasdiqlangan va reyting operatorining rasmiy veb-saytida e’lon qilingan kundan boshlab kuchga kiradi.'),

 # ------------------------------------------------------------------ ILOVALAR
 ('pb',),
 ('ilova', 1, ['Markaziy Osiyo IT universitetlari reytingini yuritish'], 'TSIKL KALENDARI'),
 ('t', ['Bosqich', 'Mazmun'], [
     ['1-bosqich. Ma’lumot yig‘ish', 'Ochiq manbalardan avtomatik yig‘ish, javoblarni saqlash va ma’lumotlarni muzlatish'],
     ['2-bosqich. Hisoblash', 'Indikatorlarni hisoblash, faollashtirish, Kref, ballar va Monte-Karlo simulyatsiyasi'],
     ['3-bosqich. Dastlabki natijalar', 'Natijalarni universitetlarga tanishib chiqish uchun taqdim etish'],
     ['4-bosqich. Murojaatlar', 'Universitet kabineti orqali kelib tushgan e’tirozlarni ko‘rib chiqish'],
     ['5-bosqich. E’lon qilish', 'Yakuniy natijalar va ochiq ma’lumotlar to‘plamini nashr etish'],
 ], [5.0, 11.5]),
 ('p', 'Har bir bosqichning aniq sanalari tsikl boshlanishidan oldin e’lon qilinadi.'),

 ('pb',),
 ('ilova', 2, ['Markaziy Osiyo IT universitetlari reytingida IT doirasiga kiruvchi'], 'ILMIY YO‘NALISHLAR RO‘YXATI'),
 ('p', 'IT doirasi OpenAlex mavzular tasnifidagi quyidagi o‘n yettita yo‘nalishdan iborat:'),
 ('i', '1) Artificial Intelligence; 2) Computational Theory and Mathematics; 3) Computer Graphics and Computer-Aided Design; 4) Computer Networks and Communications; 5) Computer Science Applications; 6) Computer Vision and Pattern Recognition; 7) Hardware and Architecture; 8) Human-Computer Interaction; 9) Information Systems; 10) Signal Processing; 11) Software; 12) Information Systems and Management; 13) Statistics, Probability and Uncertainty; 14) Computational Mechanics; 15) Electrical and Electronic Engineering; 16) Computational Mathematics; 17) Health Informatics.'),
 ('p', 'Ro‘yxat hisoblash tizimida qo‘llaniladigan konfiguratsiya fayli bilan bir xil bo‘lishi shart va tsikl davomida o‘zgartirilmaydi. Yangi yo‘nalish qo‘shish yoki mavjudini chiqarish to‘g‘risidagi qaror Metodologiya va ma’lumotlar qo‘mitasi tomonidan qabul qilinadi va keyingi tsikl boshida e’lon qilinadi.'),

 ('land',),
 ('ilova', 3, ['Markaziy Osiyo IT universitetlari reytingi indikatorlari hamda ular bo‘yicha ko‘rsatkichlarni hisoblash'], 'TARTIBI'),
 ('t', ['№', 'Indikator', 'Ustun', 'Ball', 'Turi', 'Formula'], [
     ['1', 'Sifat bo‘yicha vaznlangan mahsuldorlik', 'I', '10', 'TA ga nisbatan, logarifmik', 'ln(1 + (10P1+7P2+5P3+3P4+2P5+P6)/TA)'],
     ['2', 'IT nashrlarining iqtiboslanishi', 'I', '10', 'TA ga nisbatan, logarifmik', 'ln(1 + C/TA)'],
     ['3', 'PP(top 10%)', 'I', '9', 'ulush', '100·P_top10/PALL'],
     ['4', 'Umumiy IT nashr mahsuldorligi', 'I', '7', 'TA ga nisbatan, logarifmik', 'ln(1 + PALL/TA)'],
     ['5', 'Ochiq kirish ulushi', 'II', '10', 'ulush', '100·P_OA/PALL'],
     ['6', 'Ilmiy halollik indeksi', 'II', '12', 'ulush', '100 − min(100; 100(3R+2D+U)/P_total)'],
     ['7', 'Kompaniyalar bilan hammualliflik', 'III', '7', 'ulush', '100·P_IND/PALL'],
     ['8', 'Talabalarning xalqaro musobaqalardagi natijalari', 'III', '7', 'mutlaq, logarifmik', 'ln(1 + 9A1+5A2+3A3)'],
     ['9', 'Mintaqaviy ilmiy hamkorlik', 'IV', '7', 'ulush', 'ln(1+P_MO)·100·P_MO/PALL'],
     ['10', 'Xalqaro ilmiy hamkorlik', 'IV', '5', 'ulush', 'ln(1+P_XOR)·100·P_XOR/PALL'],
     ['11', 'Yetakchi ilmiy markazlar bilan hamkorlik', 'IV', '4', 'ulush', 'ln(1+P_TOP)·100·P_TOP/PALL'],
     ['12', 'Tarmoq va veb-infratuzilma yetukligi', 'V', '7', 'mezonlar yig‘indisi', '100 ballik mezonlar, 7 ballga keltiriladi'],
     ['13', 'Ochiq identifikatorlar va ma’lumot tayyorligi', 'V', '5', 'mezonlar yig‘indisi', '100 ballik mezonlar, 5 ballga keltiriladi'],
 ], [1.2, 6.8, 1.6, 1.4, 4.0, 11.2]),
 ('p', 'Ustunlar bo‘yicha ballar taqsimoti: I ustun – 36 ball, II ustun – 22 ball, III ustun – 14 ball, IV ustun – 16 ball, V ustun – 12 ball; jami – 100 ball.'),

 ('port',),
 ('ilova', 4, ['Markaziy Osiyo IT universitetlari reytingida qo‘llaniladigan'], 'MA’LUMOT MANBALARI'),
 ('t', ['Manba', 'Qaysi ko‘rsatkich uchun', 'Litsenziya'], [
     ['OpenAlex', 'Nashrlar, iqtiboslar, mualliflar, hamkorlik, ochiq kirish holati', 'CC0'],
     ['ROR', 'Tashkilot identifikatori va reyestr yozuvi', 'CC0'],
     ['SCImago (Scopus)', 'Jurnal kvartili (nashr yili bo‘yicha)', 'Ochiq jadval'],
     ['DOAJ, DBLP', 'Manbaning indekslanganligi', 'Ochiq'],
     ['Retraction Watch (Crossref)', 'Qaytarib olingan nashrlar', 'CC0'],
     ['OpenDOAR, ROAR', 'Institutsional repozitoriylar', 'Ochiq'],
     ['ICPC, CTFtime', 'Talabalarning musobaqa natijalari', 'Ochiq'],
     ['CA-IT Rank veb-skaneri', 'Tarmoq va veb-infratuzilma ko‘rsatkichlari', 'CC BY 4.0 (kod ochiq)'],
 ], [5.0, 8.0, 3.5]),
 ('p', 'Manbalarning barchasi ochiq va bepul foydalanish uchun mo‘ljallangan. Yopiq yoki obuna talab qiladigan manbalardan olingan ma’lumotlar hisob-kitobga kiritilmaydi.'),
]

TITLE = [
    ('right', 'Loyiha. Versiya 7.0', 10, False, 0),
    ('right', 'Muhammad al-Xorazmiy nomidagi Toshkent axborot', 10, False, 0),
    ('right', 'texnologiyalari universiteti', 10, False, 14),
    ('center', 'MARKAZIY OSIYO IT UNIVERSITETLARI REYTINGI', 15, True, 8),
    ('center', '(CENTRAL ASIA IT UNIVERSITY RANKING – CA-IT RANK)', 13, True, 20),
    ('center', 'Reyting tizimini yuritish to‘g‘risidagi', 14, True, 3),
    ('center', 'NIZOM', 16, True, 25),
]

PREAMBLE = [
 'Mazkur Nizom Muhammad al-Xorazmiy nomidagi Toshkent axborot texnologiyalari universiteti (bundan buyon matnda – reyting operatori) tomonidan yuritiladigan Markaziy Osiyo IT universitetlari reytingining metodologiyasini, ishtirok etish shartlarini, ma’lumot manbalarini, ballarni hisoblash hamda natijalarni e’lon qilish tartibini belgilaydi.',
 'CA-IT Rank davlat reytingi emas. U hech bir mamlakatning akkreditatsiya, litsenziyalash yoki moliyalashtirish jarayonini almashtirmaydi va universitetning umumiy sifatini emas, faqat uning IT sohasidagi, ochiq manbalardan o‘lchanadigan faoliyatini baholaydi.',
 'Nizom quyidagi ilovalar bilan birgalikda yagona hujjat sifatida qo‘llaniladi:',
]
PRE_ITEMS = [
 '1-ilova. Reyting tsiklining kalendari;',
 '2-ilova. IT doirasiga kiruvchi ilmiy yo‘nalishlar ro‘yxati;',
 '3-ilova. Indikatorlar hamda ular bo‘yicha ko‘rsatkichlarni hisoblash tartibi;',
 '4-ilova. Reytingda qo‘llaniladigan ma’lumot manbalari.',
]

APPROVAL = [
    'TASDIQLANDI',
    'CA-IT Rank Boshqaruv kengashining',
    '2026-yil «____» ____________dagi',
    '____-son bayonnomasi bilan',
]

# ------------------------------------------------------------------ QURILISHI

from docx.shared import RGBColor

def set_font(run, size, bold=False, italic=False):
    run.font.name = FONT
    run.font.color.rgb = RGBColor(0, 0, 0)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rpr.insert(0, rf)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs'):
        rf.set(qn(a), FONT)


def para(doc, text, align, size=12, bold=False, italic=False,
         first_indent=None, left_indent=None, after=6, before=0, style=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    if first_indent is not None:
        pf.first_line_indent = Cm(first_indent)
    if left_indent is not None:
        pf.left_indent = Cm(left_indent)
    pf.space_after = Pt(after)
    pf.space_before = Pt(before)
    pf.line_spacing = 1.12
    if text:
        set_font(p.add_run(text), size, bold, italic)
    return p


def add_table(doc, headers, rows, widths=None):
    fs = 10 if len(headers) > 4 else 11  # keng jadval bitta sahifaga sig'ishi uchun
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.autofit = widths is None
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ''
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        set_font(p.add_run(h), fs, True)
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = ''
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ((i > 0 and len(v) <= 6) or (i == 0 and len(v) <= 3)) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(1)
            set_font(p.add_run(v), fs, bold=(v == 'Jami' or (r and r[0] == 'Jami')))
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    return t


def add_page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    set_font(r, 10)
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    r._element.addnext(fld)


def build_docx(path):
    doc = docx.Document()
    st = doc.styles['Normal']
    st.font.name = FONT
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)

    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5); sec.right_margin = Cm(2.0)
    sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(2.0)
    add_page_number_footer(sec)

    J = WD_ALIGN_PARAGRAPH.JUSTIFY
    C = WD_ALIGN_PARAGRAPH.CENTER
    R = WD_ALIGN_PARAGRAPH.RIGHT

    for align, text, size, bold, after in TITLE[:3]:
        para(doc, text, R, size=size, bold=bold, after=after)
    for i, line in enumerate(APPROVAL):
        para(doc, line, R, size=11, bold=(i == 0), after=(24 if i == len(APPROVAL) - 1 else 0))
    for align, text, size, bold, after in TITLE[3:]:
        para(doc, text, C, size=size, bold=bold, after=after)

    for t in PREAMBLE:
        para(doc, t, J, first_indent=1.0, after=6)
    for t in PRE_ITEMS:
        para(doc, t, J, first_indent=0.6, after=4)

    pending_break = False
    for item in DOC:
        kind = item[0]
        if kind == 'pb':
            # Alohida bo'sh paragraf o'rniga keyingi sarlavhaga "yangi sahifadan" belgisi
            # qo'yiladi — aks holda matn sahifa oxiriga to'g'ri kelsa bo'sh sahifa paydo bo'ladi.
            pending_break = True
        elif kind == 'h1':
            para(doc, item[1], C, size=13, bold=True, before=14, after=10, style='Heading 1')
        elif kind == 'h2':
            para(doc, item[1], C, size=12, bold=True, before=10, after=6, style='Heading 2')
        elif kind == 'p':
            para(doc, item[1], J, first_indent=1.0, after=6).paragraph_format.keep_with_next = False
        elif kind == 'i':
            para(doc, item[1], J, first_indent=0.6, after=4)
        elif kind == 'f':
            para(doc, item[1], C, size=12, italic=True, before=4, after=6)
        elif kind == 't':
            add_table(doc, item[1], item[2], item[3] if len(item) > 3 else None)
            para(doc, '', J, after=0, size=6)
        elif kind == 'land':
            ns = doc.add_section(WD_SECTION.NEW_PAGE)
            ns.orientation = WD_ORIENT.LANDSCAPE
            ns.page_width, ns.page_height = Cm(29.7), Cm(21.0)
            ns.left_margin = Cm(2.0); ns.right_margin = Cm(1.5)
            ns.top_margin = Cm(1.5); ns.bottom_margin = Cm(1.5)
            ns.footer.is_linked_to_previous = False
            add_page_number_footer(ns)
        elif kind == 'port':
            ns = doc.add_section(WD_SECTION.NEW_PAGE)
            ns.orientation = WD_ORIENT.PORTRAIT
            ns.page_width, ns.page_height = Cm(21.0), Cm(29.7)
            ns.left_margin = Cm(2.5); ns.right_margin = Cm(2.0)
            ns.top_margin = Cm(2.0); ns.bottom_margin = Cm(2.0)
            ns.footer.is_linked_to_previous = False
            add_page_number_footer(ns)
        elif kind == 'ilova':
            n, lines, kindword = item[1], item[2], item[3]
            first = para(doc, 'Markaziy Osiyo IT universitetlari reytingini yuritish', R, size=10, after=0)
            if pending_break:
                first.paragraph_format.page_break_before = True
                pending_break = False
            para(doc, 'to‘g‘risidagi Nizomga', R, size=10, after=0)
            para(doc, f'{n}-ILOVA', R, size=10, bold=True, after=12)
            for ln in lines:
                para(doc, ln, C, size=13, bold=True, after=3)
            para(doc, kindword, C, size=13, bold=True, after=12)

    doc.save(path)
    return doc


# --------------------------------------------------------------------- MARKDOWN

def build_md(path):
    out = []
    out.append('# MARKAZIY OSIYO IT UNIVERSITETLARI REYTINGI')
    out.append('## (CENTRAL ASIA IT UNIVERSITY RANKING – CA-IT RANK)')
    out.append('')
    out.append('### Reyting tizimini yuritish to‘g‘risidagi NIZOM')
    out.append('')
    out.append('*Loyiha. Versiya 7.0 · Muhammad al-Xorazmiy nomidagi Toshkent axborot texnologiyalari universiteti*')
    out.append('')
    out.append('> TASDIQLANDI — CA-IT Rank Boshqaruv kengashining 2026-yil «\\_\\_\\_\\_» \\_\\_\\_\\_\\_\\_\\_\\_dagi \\_\\_\\_\\_-son bayonnomasi bilan')
    out.append('')
    for t in PREAMBLE:
        out.append(t); out.append('')
    for t in PRE_ITEMS:
        out.append('- ' + t)
    out.append('')
    for item in DOC:
        k = item[0]
        if k == 'pb':
            out.append('---'); out.append('')
        elif k == 'h1':
            out.append('## ' + item[1]); out.append('')
        elif k == 'h2':
            out.append('### ' + item[1]); out.append('')
        elif k == 'p':
            out.append(item[1]); out.append('')
        elif k == 'i':
            out.append('- ' + item[1])
        elif k == 'f':
            out.append(''); out.append('> `' + item[1] + '`'); out.append('')
        elif k in ('land', 'port'):
            continue
        elif k == 't':
            h, rows = item[1], item[2]
            out.append('')
            out.append('| ' + ' | '.join(h) + ' |')
            out.append('|' + '|'.join(['---'] * len(h)) + '|')
            for r in rows:
                out.append('| ' + ' | '.join(r) + ' |')
            out.append('')
        elif k == 'ilova':
            out.append(f'## {item[1]}-ILOVA. ' + item[3])
            out.append('')
            out.append('*' + ' '.join(item[2]) + '*')
            out.append('')
    txt = '\n'.join(out)
    while '\n\n\n' in txt:
        txt = txt.replace('\n\n\n', '\n\n')
    open(path, 'w', encoding='utf-8').write(txt + '\n')


if __name__ == '__main__':
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build_docx(os.path.join(root, 'docs', 'CA-IT_Rank_Nizom.docx'))
    build_md(os.path.join(root, 'docs', 'nizom_yakuniy.md'))
    print('ok')
