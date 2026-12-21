// CA-IT Rank — universitet logolarini lokal saqlash (bir martalik, internet kerak).
//   node scripts/fetch_logos.mjs [--force]
// rankdata.ts dagi `logo` manzillaridan yuklab, public/logos/<ROR>.<ext> ga yozadi
// va src/data/logo_manifest.json ni yaratadi. Yuklab bo'lmaganlar manifestga
// kirmaydi — sayt va PDF ularda qisqartma (short) belgisini ko'rsatadi.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const web = path.resolve(here, '..');
const force = process.argv.includes('--force');
const src = fs.readFileSync(path.join(web, 'src/data/rankdata.ts'), 'utf8');
const body = src.slice(src.indexOf('export const UNIVERSITIES: University[] = ') + 42).trim().replace(/;\s*$/, '');
const unis = JSON.parse(body);

const outDir = path.join(web, 'public/logos');
fs.mkdirSync(outDir, { recursive: true });
const manifestPath = path.join(web, 'src/data/logo_manifest.json');
const manifest = fs.existsSync(manifestPath) && !force ? JSON.parse(fs.readFileSync(manifestPath, 'utf8')) : {};

const EXT = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/svg+xml': 'svg', 'image/webp': 'webp', 'image/x-icon': 'ico', 'image/vnd.microsoft.icon': 'ico', 'image/gif': 'gif' };
let ok = 0, skip = 0;
const failed = [];

for (const u of unis) {
  if (!u.logo) { failed.push(`${u.id} (manzil yo'q)`); continue; }
  if (manifest[u.id] && fs.existsSync(path.join(web, 'public', manifest[u.id]))) { skip++; continue; }
  try {
    const res = await fetch(u.logo, { redirect: 'follow', headers: { 'User-Agent': 'CA-IT-Rank/1.0 (logo cache)' } });
    // Google favicon xizmati logo topilmasa 404 bilan umumiy "globus" belgisini qaytaradi — uni olmaymiz.
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const type = (res.headers.get('content-type') || '').split(';')[0].trim();
    const ext = EXT[type];
    if (!ext) throw new Error(`rasm emas: ${type}`);
    const buf = Buffer.from(await res.arrayBuffer());
    if (buf.length < 100) throw new Error('juda kichik fayl');
    const rel = `logos/${u.id}.${ext}`;
    fs.writeFileSync(path.join(web, 'public', rel), buf);
    manifest[u.id] = rel;
    ok++;
    console.log(`OK   ${u.id} ${u.short} -> ${rel} (${buf.length} bayt)`);
  } catch (e) {
    failed.push(`${u.id} ${u.short}: ${e.message}`);
    console.log(`XATO ${u.id} ${u.short}: ${e.message}`);
  }
}

fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 1) + '\n');
console.log(`\nYuklandi: ${ok}, avvaldan bor: ${skip}, bo'lmadi: ${failed.length}`);
if (failed.length) console.log(failed.join('\n'));
