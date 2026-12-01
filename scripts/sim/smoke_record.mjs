// Ø¨Ø±Ø±Ø³ÛŒ Ø³Ø±ÛŒØ¹: Ø¶Ø¨Ø· ÙˆÛŒØ¯ÛŒÙˆ Ø§Ø² ØµÙØ­Ù‡ Ø´Ø¨ÛŒÙ‡â€ŒØ³Ø§Ø² Ø¨Ø§ Chrome Ø³ÛŒØ³ØªÙ…
import { chromium } from './pw.mjs';
import fs from 'node:fs';

const OUT = 'docs/videos/_smoke';
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({ channel: 'chrome' });
const ctx = await browser.newContext({
  viewport: { width: 1280, height: 800 },
  recordVideo: { dir: OUT, size: { width: 1280, height: 800 } },
  locale: 'fa-IR',
});
const page = await ctx.newPage();
await page.goto('http://127.0.0.1:8765/');
await page.waitForTimeout(1500);
await page.click('text=â–¶ï¸ Ø´Ø±ÙˆØ¹ Ú¯ÙØªÚ¯Ùˆ (/start)');
await page.waitForTimeout(2000);
await ctx.close();
await browser.close();
console.log('videos:', fs.readdirSync(OUT));

