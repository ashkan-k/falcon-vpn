// اسکرین‌شات‌های مستندسازی راند ۲ (ربات + صفحه راهنما)
import { chromium, ROOT } from './pw.mjs';
import fs from 'node:fs';
import path from 'node:path';

const OUT = path.join(ROOT, 'docs', 'falcon', 'images');
fs.mkdirSync(OUT, { recursive: true });

const SIM = 'http://127.0.0.1:8765/';
const PANEL = 'http://127.0.0.1:8010';
const wait = (p, ms = 900) => p.waitForTimeout(ms);

const post = async (url, body) => {
  await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
};

const browser = await chromium.launch({ channel: 'chrome' });
const ctx = await browser.newContext({ viewport: { width: 1180, height: 900 }, locale: 'fa-IR' });
const page = await ctx.newPage();

// ۱) ربات: سرویس تست، غیرفعال‌شده (صفحه سرویس می‌ماند)
await post(SIM + 'api/reset');
await page.goto(SIM, { waitUntil: 'networkidle' });
await wait(page, 900);
await page.click('#btn-start');
await wait(page, 1200);
await post(SIM + 'api/send', { text: '🎁 تست رایگان ۵۰۰ مگ' });
await wait(page, 1500);
await post(SIM + 'api/send', { text: '🔗 سرویس های من' });
await wait(page, 1300);
await post(SIM + 'api/callback', { data: 'svc:open:falcon_704512309_trial' });
await wait(page, 1500);
await post(SIM + 'api/callback', { data: 'svc:toggle:falcon_704512309_trial' });
await wait(page, 1800);
await page.evaluate(() => {
  const msgs = document.querySelectorAll('.msg');
  const last = msgs[msgs.length - 1];
  if (last) last.scrollIntoView({ block: 'start' });
});
await wait(page, 800);
await page.screenshot({ path: path.join(OUT, 'bot-service-disabled.png') });

// ۲) صفحه راهنما (بالای صفحه)
const href = await (async () => {
  const st = await (await fetch(SIM + 'api/state')).json();
  for (const ev of [...st.events].reverse()) {
    for (const row of (ev.markup?.rows || [])) {
      for (const b of row) if (b.url && b.url.includes('/s/')) return b.url;
    }
  }
  return null;
})();
if (!href) throw new Error('guide url not found');
await page.goto(href, { waitUntil: 'networkidle' });
await wait(page, 1400);
await page.screenshot({ path: path.join(OUT, 'guide-page-top.png'), fullPage: false });

// ۳) پنل: لیست پلن‌ها
await page.goto(PANEL + '/falcon/login/', { waitUntil: 'domcontentloaded' });
await wait(page, 400);
await page.fill('input[name="username"]', 'admin');
await page.fill('input[name="password"]', 'Falcon@2026');
await page.click('button[type="submit"]');
await page.waitForLoadState('domcontentloaded');
await wait(page, 900);
await page.goto(PANEL + '/falcon/plans/', { waitUntil: 'networkidle' });
await wait(page, 500);
await page.screenshot({ path: path.join(OUT, 'panel-plans.png') });
await page.goto(PANEL + '/falcon/plans/add/', { waitUntil: 'networkidle' });
await wait(page, 500);
await page.screenshot({ path: path.join(OUT, 'panel-plan-form.png') });

await browser.close();
console.log('saved to', OUT);
