/**
 * CA-IT Rank — universitet PDF hisobotlarini yaratish.
 *
 * Avval dev serverni ishga tushiring:   npm run dev
 * So'ng boshqa oynada:                  npx tsx scripts/generate_pdfs.ts [parametrlar]
 *
 * Parametrlar:
 *   --lang=UZ,EN,RU     qaysi tillarda yaratish (sukut bo'yicha uchalasi)
 *   --only=ID1,ID2      faqat ko'rsatilgan ROR ID lar uchun
 *   --force             mavjud PDF larni ham qayta yaratish (ma'lumot yangilanganda shart)
 *   --base=URL          dev server manzili (sukut: http://localhost:5173)
 *   --analytics-only    faqat mintaqaviy tahlil hisobotini (analytics.pdf) yaratish
 *
 * Natija: public/reports/<uz|en|ru>/<ROR_ID>.pdf va public/reports/<uz|en|ru>/analytics.pdf
 * (tahlil hisoboti --only berilmaganda har doim qayta yaratiladi)
 */
import puppeteer from 'puppeteer';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { UNIVERSITIES } from '../src/data/rankdata';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const args = process.argv.slice(2);
const arg = (name: string) => args.find((a) => a.startsWith(`--${name}=`))?.split('=').slice(1).join('=');
const force = args.includes('--force');
const base = (arg('base') || 'http://localhost:5173').replace(/\/$/, '');
const langs = (arg('lang') || 'UZ,EN,RU').split(',').map((l) => l.trim().toUpperCase()).filter((l) => ['UZ', 'EN', 'RU'].includes(l));
const only = arg('only')?.split(',').map((s) => s.trim()).filter(Boolean);
const analyticsOnly = args.includes('--analytics-only');

async function generatePdfs() {
  const unis = analyticsOnly ? [] : only ? UNIVERSITIES.filter((u) => only.includes(u.id)) : UNIVERSITIES;
  console.log(`${unis.length} ta universitet × ${langs.length} til (${langs.join(', ')}). Majburiy qayta yaratish: ${force ? 'ha' : "yo'q"}`);

  // PUPPETEER_EXECUTABLE_PATH berilgan bo'lsa, o'sha brauzer ishlatiladi
  // (CI yoki tizimda o'rnatilgan Chromium uchun).
  const execPath = process.env.PUPPETEER_EXECUTABLE_PATH;
  const browser = await puppeteer.launch({
    args: ['--no-sandbox', '--font-render-hinting=none'],
    ...(execPath ? { executablePath: execPath } : {}),
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 794, height: 1123, deviceScaleFactor: 2 });

  let made = 0, skipped = 0;
  const failed: string[] = [];

  for (const lang of langs) {
    const outDir = path.join(__dirname, '../public/reports', lang.toLowerCase());
    fs.mkdirSync(outDir, { recursive: true });

    // Mintaqaviy tahlil hisoboti (ma'lumot o'zgarsa ham doim yangilanadi)
    if (!only || analyticsOnly) {
      const aPath = path.join(outDir, 'analytics.pdf');
      try {
        await page.goto(`${base}/?pdf_mode=analytics&lang=${lang}`, { waitUntil: 'networkidle0', timeout: 60000 });
        await page.waitForSelector('[data-pdf-ready="1"]', { timeout: 30000 });
        await page.evaluate(() => (document as any).fonts?.ready);
        await page.pdf({ path: aPath, format: 'A4', printBackground: true, preferCSSPageSize: true, margin: { top: '0', right: '0', bottom: '0', left: '0' } });
        made++;
        console.log(`[${lang}] analytics.pdf — tayyor`);
      } catch (e) {
        failed.push(`${lang}/analytics`);
        console.error(`[${lang}] analytics — XATO:`, e);
      }
    }

    for (const uni of unis) {
      const pdfPath = path.join(outDir, `${uni.id}.pdf`);
      if (!force && fs.existsSync(pdfPath)) { skipped++; continue; }

      const url = `${base}/?uni=${uni.id}&pdf_mode=1&lang=${lang}`;
      try {
        await page.goto(url, { waitUntil: 'networkidle0', timeout: 60000 });
        await page.waitForSelector('[data-pdf-ready="1"]', { timeout: 30000 });
        await page.evaluate(() => (document as any).fonts?.ready);
        await page.pdf({
          path: pdfPath,
          format: 'A4',
          printBackground: true,
          preferCSSPageSize: true,
          margin: { top: '0', right: '0', bottom: '0', left: '0' },
        });
        made++;
        console.log(`[${lang}] ${uni.short || uni.id} (${uni.id}) — tayyor`);
      } catch (e) {
        failed.push(`${lang}/${uni.id}`);
        console.error(`[${lang}] ${uni.id} — XATO:`, e);
      }
    }
  }

  await browser.close();
  console.log(`\nYaratildi: ${made}, o'tkazib yuborildi (mavjud): ${skipped}, xato: ${failed.length}`);
  if (failed.length) {
    console.log('Xato bo\'lganlar:', failed.join(', '));
    process.exitCode = 1;
  }
}

generatePdfs().catch((e) => { console.error(e); process.exit(1); });
