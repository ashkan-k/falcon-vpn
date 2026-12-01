// اسکرین‌شات صفحات پنل برای بازبینی چشمی
import { chromium, ROOT } from './pw.mjs';
import path from 'node:path';

const OUT = path.join(ROOT, 'scripts', 'sim', 'frames');
const BASE = 'http://127.0.0.1:8010';

const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });

await page.goto(BASE + '/falcon/login/', { waitUntil: 'domcontentloaded' });
await page.fill('input[name="username"]', 'admin');
await page.fill('input[name="password"]', 'Falcon@2026');
await Promise.all([page.waitForNavigation({ waitUntil: 'networkidle' }).catch(() => {}), page.click('button[type="submit"]')]);

for (const [name, url] of [
  ['panel-plans', '/falcon/plans/'],
  ['panel-plans-unlimited', '/falcon/plans/?cat=unlimited'],
  ['panel-plan-add', '/falcon/plans/add/'],
]) {
  await page.goto(BASE + url, { waitUntil: 'networkidle' });
  const file = path.join(OUT, `${name}.png`);
  await page.screenshot({ path: file, fullPage: false });
  console.log('saved', file);
}
await browser.close();
