// استخراج چند فریم از ویدیوهای webm برای بازرسی چشمی
import { chromium } from './pw.mjs';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = 'C:/Users/Ashkan/Desktop/Projects/falcon-vpn';
const video = process.argv[2];
const times = (process.argv[3] || '0.5,0.9').split(',').map(Number);
const outDir = path.join(ROOT, 'scripts', 'sim', 'frames');
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const url = 'http://127.0.0.1:8765/videos/' + encodeURIComponent(video);
await page.setContent(`
  <body style="margin:0;background:#000">
    <video id="v" src="${url}" style="width:1280px;height:800px" preload="auto"></video>
  </body>
`);
await page.waitForFunction(() => {
  const v = document.getElementById('v');
  return v && v.readyState >= 2 && v.duration > 0;
}, { timeout: 15000 });
const duration = await page.evaluate(() => document.getElementById('v').duration);
console.log('duration', duration.toFixed(1));
await page.evaluate(async () => {
  const v = document.getElementById('v');
  v.muted = true;
  await v.play();
  v.pause();
});
for (const t of times) {
  await page.evaluate(async (tt) => {
    const v = document.getElementById('v');
    await new Promise((resolve) => {
      const done = () => {
        v.removeEventListener('seeked', done);
        resolve();
      };
      v.addEventListener('seeked', done);
      v.currentTime = tt;
      setTimeout(done, 2500);
    });
  }, t * duration);
  await page.waitForTimeout(600);
  const name = `${path.basename(video, '.webm')}-${String(Math.round(t * 100)).padStart(3, '0')}.png`;
  await page.screenshot({ path: path.join(outDir, name) });
  console.log('saved', name);
}
await browser.close();
